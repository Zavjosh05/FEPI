# Tareas · Revisión del 10 de diciembre (registro, visita, dictámenes, Comité y flujos de prueba)

**Sistema de programas de PROBOSQUE 2026 · rama `mejoras-operacion` · 10 de diciembre de 2026 · bitácora `W-51`**

Este documento convierte en tareas las 33 anotaciones de la revisión del 10 de diciembre. Cada tarea dice:

- qué cambia y en qué archivos;
- cómo se acepta;
- con qué prueba se comprueba.

**Todavía no se ha cambiado nada del código.**

Las tareas están repartidas en **dos partes, A y B**, que pueden trabajar al mismo tiempo dos agentes distintos:

- **No comparten archivos.** Cada archivo tiene un solo dueño, así que al juntar las ramas no hay conflictos.
- **Ninguna espera a la otra.** Lo que necesita las dos (las guías de prueba, el manual, la especificación y la
  bitácora consolidada) queda en un **Cierre** que se hace después de unirlas.

- Antes de repartir hay un **Paso 0** de preparación, corto y sin cambios de comportamiento.

Las anotaciones particulares de PEG se extendieron a los seis programas siempre que aplican. Las que se repetían se
juntaron en una sola tarea; la matriz de la sección 9 dice dónde quedó cada una.

## 1. Cómo se revisó

- Se leyó el código de cada pantalla mencionada:
  - registro (`recepcion/`);
  - requisitos y validación;
  - visita de campo (`nucleo/views.py`, `recepcion/campo.py`, `estaticos/js/campo_mapa.js`);
  - dictamen técnico y dictamen jurídico (`dictamen/`);
  - Comité (`dictamen/templates/dictamen/aprobacion/`);
  - convocatorias e histórico (`convocatorias/`);
  - avisos (`estaticos/js/mensajes.js`, `registro_formulario.js`).

- Se leyeron los datos que configuran esas pantallas:
  - `datos/formularios_programas.json`;
  - `datos/aplicabilidad_criterios.json`;
  - `datos/dictamen.json`;
  - `datos/convocatorias_2026.json`;
  - `datos/asignacion.json`;
  - las reglas de los seis programas en `reglas/*.json`.

- Se leyeron las guías de llenado y su generador (`herramientas/generar_datos_prueba_programas.py`).
- Se recorrió el sistema local con dos usuarios de demostración: `del_amecameca` en el registro de PEG y `tec_amecameca`
  en `/campo/`, con el folio de prueba `CC-2026-AME-0018`. También se revisó `/historico/`.

## 2. Lo que se encontró al revisar

Además de lo que se pidió, la revisión encontró estas fallas, que se registran en la bitácora como problemas:

| Id | Falla encontrada | Dónde | Tarea |
| --- | --- | --- | --- |
| P-68 | «Usar sugerencia» de **cualquier** CURP llena siempre los campos de fecha, sexo y entidad del solicitante (FO-PB-502) o del Guardabosque. Con la CURP del Presidente del Comisariado pone la fecha de nacimiento de **otra persona**; si esos campos ya tenían algo, no hace nada y no avisa. Pasa en PEG y en todo núcleo agrario (MFS, RHF, PSA). | `estaticos/js/curp_sugerencias.js` (el clic llena `f502_*` sin importar la CURP) | A-02 |
| P-69 | La visita de **corrección** del polígono no se puede cerrar: el servicio exige «Indique el motivo del cambio del polígono», y la pantalla del técnico en `/campo/` no tiene ese campo. | `recepcion/servicios.py` `registrar_poligono` (línea 1119), llamado desde `recepcion/campo.py` sin `motivo_cambio` | B-02 |
| P-70 | PEG-REQ-01 (Solicitud Única) **la genera el sistema**, pero en la pestaña «Requisitos» aparece como documento por subir y no deja guardar sin archivo («Adjunte el archivo digitalizado del requisito»). | `recepcion/servicios.py` `revisar_requisito`; `_fila_requisito.html` | A-09 |
| P-71 | La revisión de propiedad del dictamen jurídico usa el fundamento de **CC** (8.1.1.2 fr. VII) en los seis programas. Solo marca como «Propiedad» los requisitos de CC (`datos/dictamen.json` → `"requisitos": {"CC": […]}`). También pide superficie en PEG, que no la maneja. | `datos/dictamen.json`, `dictamen/juridico.py`, `juridico/dictaminar.html` | B-09 |
| P-72 | Una visita **cerrada** en `/campo/` no muestra el mapa, el polígono levantado, la constancia ni los archivos generados: solo una línea de texto. | `nucleo/templates/nucleo/campo_visita.html` | B-04 |
| P-73 | El municipio del registro ofrece los **125 municipios**, aunque la ventanilla solo puede recibir los de su Delegación. Hoy el error se ve después de elegir. | `recepcion/forms.py` (`queryset` sin filtrar) | A-05 |
| P-74 | En PEG, el folio anterior se pide **dos veces**: «Folio de predio ya registrado» y «Folio de participación anterior». El primero aparece aunque no sea refrendo. | `registrar.html` (sección 4); `formularios_programas.json` (`folios_refrendo_anteriores`) | A-04 |
| P-75 | Las guías de llenado mandan a registrar el resultado de la visita y el polígono en la pestaña «Ubicación», pero desde `HU-8.6` la visita la cierra el técnico en `/campo/`. La pantalla de «Ubicación» todavía tiene esos formularios. | `generar_datos_prueba_programas.py` (pasos 2 a 4) y `pestanas/ubicacion.html` | B-03, C-03 |

Otras cosas que se comprobaron y que dan forma a las tareas:

- **El visor de archivos ya existe** (`estaticos/js/visor_archivos.js`: PDF, imagen y polígono). Solo se usa en
  «Documentos», «Expediente digital» y `/campo/`. En «Requisitos», «Validar» y en el dictamen jurídico los archivos se
  abren en otra pestaña. El mapa del polígono en el visor no tiene mapa base.

- **Las casillas «No tiene…»** son tres, todas en el FO-PB-502 de `registrar.html`: segundo apellido, teléfono fijo y
  red social.

- **El número sin explicación del Comité** es el campo «Lugar» de la columna «Ajuste del Comité» (`_listados.html`,
  línea 44). Es un `input type=number` sin etiqueta visible.

- **Asistentes y sentido de la votación** son texto libre (`ActaForm` en `dictamen/formularios/aprobacion.py`). La
  sesión ya tiene sus integrantes (`sesion.integrantes`).

- **Formatos en DOCX.** Todos los formatos de la ficha y del histórico apuntan al `.docx` del sitio de PROBOSQUE
  (`datos/convocatorias_2026.json`).

- **Histórico.** La columna «Beneficiarias» repite el mismo número dos veces, una a cada lado de la barra. La barra se
  compara con «el programa con más beneficiarias del periodo filtrado», una medida que no dice nada útil. PEG muestra
  «0.00 ha» aunque no maneja superficie.

- **Mapa del técnico.** No se reprodujo el error 404: con `tec_amecameca`, la visita abierta de `CC-2026-AME-0018`
  carga el mapa y `poligonos.json` responde 200. La tarea B-04 incluye reproducirlo con el caso exacto antes de
  corregir. Hay dos causas probables:

  - Una visita reasignada: el técnico anterior deja de ver el expediente y su enlace da 404.
  - El mapa base: el servidor público de teselas de OpenStreetMap exige identificar la aplicación y no permite uso
    intensivo; puede rechazar las peticiones.

- **Sesión del Comité.** La convocatoria exige la anticipación de las Reglas (`dictamen/sesiones.py`,
  `anticipacion_requerida`). Por eso hoy la guía sigue con folios distintos de la demostración después del Comité.

## 3. Reglas del reparto (para que A y B no choquen)

1. **Un archivo, un dueño.** Cada parte solo modifica los archivos de su lista (secciones 5 y 6). Si una tarea
    necesita un archivo de la otra parte, no lo toca: deja la nota en su archivo de parte y lo resuelve el Cierre.

2. **Solo B crea migraciones** (`nucleo` y `recepcion`). A no cambia modelos. Así no hay migraciones con el mismo
    número ni dos «hojas» que unir.

3. **Estilos.**
    - A es dueño de `estaticos/css/probosque.css` y de `plantillas/base.html`.
    - B pone sus estilos en un archivo nuevo, `estaticos/css/operacion.css`. Lo carga desde el bloque `estilos` de sus
     propias plantillas, que ya existe en `expediente.html` y en las de `dictamen/`.

4. **Pruebas.**
    - Cada parte crea sus archivos de prueba nuevos con el prefijo de la historia (`test_hu_1_1_…`, `test_hu_2_2_…`).
    - Los archivos de prueba que hoy cubren pantallas de las dos partes solo se editan en las funciones de pantallas
     propias, sin reordenar ni reformatear el archivo. Son `e2e/test_recorridos.py`,
     `e2e/test_recorrido_sprint_*_completo.py`, `test_cambios_procesos.py` y `test_nucleo_tropiezos_interfaz*.py`.

    - El ayudante de los seis flujos completos se divide en el Paso 0.

5. **Bitácora, avance y tablero sin conflictos.**
    - Durante el trabajo, cada parte escribe sus renglones de bitácora y avance en su propio archivo:
     `documentacion/5_seguimiento/parte_A.md` o `parte_B.md`.

    - Cada parte toma sus identificadores de un bloque reservado:
        - **A:** `D-116` a `D-130` y `P-76` a `P-85`.
        - **B:** `D-131` a `D-146` y `P-86` a `P-95`.
        - **Cierre:** `G-14` y `W-52`.
    - En el tablero de `AGENTS.md`, cada parte edita **solo su renglón**. Los dos renglones quedan separados por el de
     `W-51`.

6. **Documentos compartidos.** El manual, la guía de inicio, el README del sistema, `especificacion/modelo.json`, la
    propuesta, `CAMBIOS_HU.md`, las guías de llenado y su generador se cambian **solo en el Cierre**.

7. **Cada tarea se cierra** con un commit propio (`HU-x.y: …`), sus pruebas en verde y el renglón en su archivo de
    parte. Al terminar la parte, también corre la batería completa **de día**: de noche fallan pruebas de fechas por la
    hora UTC, como ya dice `AGENTS.md`.

## 4. Paso 0 · Preparación común (antes de repartir)

Lo hace una sola persona, en un commit, **sin cambiar el comportamiento del sistema**:

| # | Qué | Aceptación |
| --- | --- | --- |
| P0-1 | Dividir `pruebas/e2e/_flujo_programa.py` (una función de 450 líneas) en dos módulos. `_flujo_ventanilla.py` cubre registro, requisitos, envío y validación (dueño A). `_flujo_operacion.py` cubre visita, dictámenes, Comité y lo que sigue (dueño B). `ejecutar_flujo_programa` solo los llama en orden. | Los seis `test_flujo_completo_<prog>.py` siguen en verde sin otro cambio. |
| P0-2 | Crear `documentacion/5_seguimiento/parte_A.md` y `parte_B.md`, cada uno con su tabla de bitácora, su tabla de avance y sus identificadores reservados. En el tablero, dejar un renglón «Por tomar» para cada parte, con su lista de archivos, arriba y abajo del renglón `W-51`. | Los archivos existen; los renglones del tablero no se tocan entre sí. |
| P0-3 | Crear `herramientas/revisar_textos.py`. Entra con cada rol de demostración y recorre las pantallas de una lista de direcciones (opción `--parte A`, `--parte B` o `--todo`). En el texto visible busca palabras sin tilde o sin ñ de una lista base: «poligono», «numero», «tecnico», «telefono», «revision», «ubicacion», «validacion», «verificacion», «direccion», «anio», «informacion», «pagina», «razon», «sesion», «tambien», «credito», «Mexico», «Delegacion», «Senor», «ano»… La lista se puede ampliar. | Corre en la imagen de pruebas e imprime pantalla, palabra y fragmento. No corrige nada. |
| P0-4 | Confirmar con Joshua los supuestos S-1 a S-12 (sección 8). | Respuesta anotada en los dos archivos de parte. |

## 5. Parte A · Ventanilla, requisitos, validación y páginas públicas

**Archivos de A (dueño exclusivo):**

- **Formularios, vistas y servicios:** `recepcion/forms.py`, `recepcion/views.py`, `recepcion/urls.py`,
  `recepcion/servicios.py` (solo `revisar_requisito` y lo del registro), `recepcion/formularios_dinamicos.py`.

- **Plantillas de recepción:** `recepcion/templates/recepcion/registrar.html`, `_fila_requisito.html`, `validar.html`,
  `pestanas/requisitos.html`, `pestanas/validacion.html`, `pestanas/documentos.html`, `_campo.html`.

- **Páginas públicas:** `convocatorias/` completo.
- **JavaScript:** `estaticos/js/registro_formulario.js`, `curp_sugerencias.js`, `mensajes.js`, `avisos.js`,
  `archivos.js`, `visor_archivos.js`, `conservar_formularios.js`, `mapa_registro.js`, `ficha_filtro.js`.

- **Estilos y plantilla base:** `estaticos/css/probosque.css`, `plantillas/base.html`.
- **Datos:** `datos/formularios_programas.json`, `datos/formatos_documentos.json`, `datos/convocatorias_2026.json`,
  `datos/historico_programas.json` y los nuevos `datos/textos_requisitos_persona.json` y
  `datos/asentamientos_edomex.json`.

- **Formatos en PDF:** carpeta nueva `estaticos/formatos/2026/`.
- **Pruebas:** `test_hu_1_1*.py`, `test_hu_1_2.py`, `test_hu_1_4.py`, `test_hu_8_1.py`, `test_hu_8_2.py`,
  `test_nucleo_mensajes_flotantes.py`, `test_nucleo_curp.py`, `e2e/test_recorrido_hu_1_1_*.py`,
  `e2e/test_recorrido_hu_8_1*.py`, `e2e/test_recorrido_mensajes_foco.py`, `e2e/_flujo_ventanilla.py`.

| # | Tarea | Anotaciones |
| --- | --- | --- |
| A-01 | Datos obligatorios y opcionales visibles en todo el registro | 2, 17 |
| A-02 | «Usar sugerencia» de la CURP: explicado y para la persona correcta | 3 |
| A-03 | Colonia o localidad como lista desplegable | 4 |
| A-04 | Folio del registro anterior solo si «Es refrendo» | 5 |
| A-05 | Solo los municipios de la Delegación | 6 |
| A-06 | Campos que dependen de otro: se habilitan solo si aplica | 7 |
| A-07 | Casillas de documentos: PEG casilla 1, subnumeración y sin filas «No aplica» | 8, 9, 13, 18 |
| A-08 | El texto de cada requisito según el tipo de persona | 19 |
| A-09 | Requisitos y validación: lo ya registrado no se pide otra vez; visor de archivos | 10, 11, 18 |
| A-10 | Avisos de error: solo el flotante, foco en orden y sin barra de desplazamiento | 23, 24 |
| A-11 | Formatos oficiales en PDF en la ficha y en el histórico | 20 |
| A-12 | Histórico: columnas de beneficiarias que se entiendan | 1 |
| A-13 | Tildes y ñ en las pantallas de A | 29 |

### A-01 · Datos obligatorios y opcionales visibles en todo el registro (HU-1.1)

**Problema.**

- **PEG, sección 2.** Ningún campo tiene marca: nombre, CURP, RFC, teléfono, correo y «Representante legal o
  comisariado».

- **Lo que pide el servidor no se ve.** Exige el nombre en `RegistroSolicitudForm.clean` y el correo en PEG, para el
  aviso de faltantes, pero la pantalla no lo dice.

- **Campos que no aplican a un núcleo agrario.** Un ejido no tiene CURP. «Representante legal o comisariado» repite
  la sección I.3 del Comisariado.

- **Casillas «No tiene…».** Las tres casillas del FO-PB-502 obligan a marcar algo para dejar un campo vacío.

**Cambio.**

1. Una sola fuente dice si un campo es obligatorio. Se agrega `obligatorio` en la configuración de cada campo de la
    sección 2 en `formularios_programas.json`, por programa y tipo de persona. Con esa misma fuente:

    - la plantilla pinta el asterisco y una leyenda al inicio («* Dato obligatorio»);
    - el servidor valida.

2. En PEG y en todo núcleo agrario:
    - no se muestra «CURP» del solicitante ni «Representante legal o comisariado»;
    - el nombre queda «Nombre del ejido o comunidad *»;
    - el correo queda marcado como obligatorio en PEG.

3. Se quitan las casillas «No tiene segundo apellido», «No tiene teléfono fijo» y «No tiene red social». Esos campos
    quedan **opcionales**. Si van vacíos, el FO-PB-502 imprime lo mismo que hoy con la casilla marcada (supuesto S-8).
    Se revisan también las demás casillas que solo sirven para decir «no tengo» y que no salen de una regla.

**Aceptación.**

- En los seis programas y en cada tipo de persona, todo campo que el servidor exige tiene asterisco, y todo campo con
  asterisco lo exige el servidor.

- El registro sin segundo apellido, sin teléfono fijo y sin red social pasa sin marcar casillas, y el PDF imprime
  igual que antes.

**Pruebas.**

- `test_hu_1_1_obligatorios_visibles.py`: recorre programas y tipos de persona y compara la configuración con la
  validación.

- La comprobación del PDF del FO-PB-502 sin los tres datos.

### A-02 · «Usar sugerencia» de la CURP: explicado y para la persona correcta (HU-1.1, P-68)

**Cambio.**

- **Cada CURP llena solo los campos de su misma persona.** Se agrega un mapa CURP → campos de fecha, sexo, entidad y
  nacionalidad: solicitante (FO-PB-502), Guardabosque (sección 3 de PEG), segunda persona beneficiaria y persona
  cobeneficiaria.

- **Comisariado.** Presidente, secretario y tesorero no tienen campos de fecha ni de sexo. **No se muestra el botón**:
  solo la validación de la CURP y el aviso de iniciales.

- **El botón se llama «Llenar con la CURP».** Junto a él hay un texto corto: «Llena fecha de nacimiento, sexo y
  entidad de &lt;persona&gt; con lo que dice la CURP; no cambia lo que ya escribió».

- **Al pulsarlo, siempre hay respuesta visible:** «Se llenaron: fecha de nacimiento, sexo» o «No había campos vacíos
  que llenar».

**Aceptación.**

- Con la CURP del Presidente de PEG, la fecha del Guardabosque no cambia.
- Con la del Guardabosque, se llenan sus campos de la sección 3.
- Hay mensaje en los dos casos.

**Pruebas.**

- `e2e/test_recorrido_hu_1_1_curp.py`, ampliado con PEG y MFS (Comisariado).

### A-03 · Colonia o localidad como lista desplegable (HU-1.1)

**Cambio.**

- La colonia del domicilio (FO-PB-502 y Guardabosque de PEG) es una lista de las colonias del código postal que se
  captura.

- La lista sale de un catálogo copiado en el repositorio, `datos/asentamientos_edomex.json`, con los códigos postales
  de 50000 a 57999. No hay consultas a servicios externos (sección 7 de `AGENTS.md`). Fuente propuesta: supuesto S-1.

- Al cambiar el código postal, la lista se recarga sin perder lo demás del formulario.
- Si el código postal no está en el catálogo, o la colonia no aparece, la opción «Otra (escribir)» abre un campo de
  texto.

**Aceptación.**

- Con el código postal 56900 aparecen las colonias de Amecameca.
- Con un código postal inexistente aparece solo «Otra (escribir)».
- Lo capturado se conserva en los errores de registro, igual que P-47.

**Pruebas.**

- `test_hu_1_1_colonias.py`: catálogo, validación en servidor y conservación del dato.

### A-04 · Folio del registro anterior solo si «Es refrendo» (HU-1.1, P-74)

**Cambio.**

- El campo del folio anterior aparece **solo** si se marca «Es refrendo». Al desmarcarlo, se oculta y se limpia; el
  servidor ignora el valor si no es refrendo.

- En PEG se queda **un solo campo**: se fusiona `folios_refrendo_anteriores` con el folio del registro anterior.
- La etiqueta dice qué folio se busca: «Folio de la solicitud del ejercicio anterior». Desde `D-80` solo se muestra el
  folio de la solicitud, no el `PRED-`.

**Aceptación.**

- Sin «Es refrendo», el campo no existe en la página.
- Con «Es refrendo», el campo es obligatorio y se valida contra los expedientes del programa.

**Pruebas.**

- `test_hu_1_1_refrendo.py`, ampliado.

### A-05 · Solo los municipios de la Delegación (HU-1.1, P-73)

**Cambio.**

- La lista de municipios ofrece **solo** los de la Delegación de la ventanilla que registra, sin el sufijo «— DRF …».
- Debajo va un enlace «¿El predio está en otro municipio?» que abre un buscador. El buscador dice qué Delegación le
  toca, con su dirección, teléfono y horario (supuesto S-2), y no permite registrar.

- El servidor rechaza un municipio de otra Delegación aunque se fuerce el valor.

**Aceptación.**

- `del_amecameca` solo ve los municipios de Amecameca.
- El buscador con «Toluca» muestra la DRF Toluca.
- Un POST con un municipio ajeno da error junto al campo.

**Pruebas.**

- `test_hu_1_1_municipios_delegacion.py`.
- **Aviso para el Cierre:** el tramo 2 de las guías («Registro en una Delegación que no corresponde») cambia por el
  buscador.

### A-06 · Campos que dependen de otro: se habilitan solo si aplica (HU-1.1)

**Cambio.**

- En `formularios_programas.json`, cada campo puede tener `depende_de`: el campo y el valor que lo activan. Un campo
  que no está activo:

  - se ve deshabilitado (o no se muestra);
  - se limpia;
  - no se envía.

  El servidor ignora los campos inactivos.

- **PEG.** La casilla nueva «Se registra persona cobeneficiaria (8.1.6 h)» habilita su nombre y su CURP.
- **Otros programas:**
  - calidad jurídica «Otro» habilita «Especifique» (`calidad_juridica_otro`);
  - «¿Beneficiado por otro programa?» igual a Sí habilita «¿Dónde / qué programa?» (`otro_programa_donde`).

- Se revisan todos los campos con «(si respondió Sí)», «si aplica» o «Especifique».

**Aceptación.**

- Con la casilla sin marcar, el nombre y la CURP de la persona cobeneficiaria no se pueden escribir y no se guardan.
- Con la casilla marcada, la CURP se valida.

**Pruebas.**

- `test_hu_1_1_campos_dependientes.py`.

### A-07 · Casillas de documentos: PEG casilla 1, subnumeración y sin filas «No aplica» (HU-1.1)

**Cambio.**

1. **PEG casilla 1 (PEG-REQ-02, propiedad del núcleo).**
    - Pasa a **obligatoria**, sin la opción «No aplica».
    - Admite «Obra en PROBOSQUE» con fecha **también fuera de refrendo**, porque la propia regla dice «se considerará por
     cumplido» si la documentación obra en PROBOSQUE (supuesto S-9).

2. **Requisito 1 de PEG (PEG-REQ-01, Solicitud Única).**
    - No se sube: el sistema la genera con lo capturado y la firma.
    - La pantalla lo dice en «Documentos que genera el sistema», con su clave: «PEG-REQ-01 · Solicitud Única · la
     genera el sistema; no se sube».

    - La guía de PEG lo explica en el Cierre.

3. **Subnumeración.** Cuando una casilla del formato tiene varios requisitos, se numeran 3.1 y 3.2, 5.1 y 5.2, 6.1 y
    6.2, 7.1, 7.2 y 7.3 (supuesto S-10). El orden de las casillas del formato no cambia.

4. **Lo que no aplica se quita.**
    - Las casillas que no aplican al perfil **no se pintan**: ya no hay filas grises con «No aplica a este perfil»
     (punto 18). La numeración oficial de las que sí aplican se conserva (por ejemplo, 3 y luego 5).

    - En los documentos opcionales se quita la opción «No aplica»: si no se adjunta archivo, no se registra nada.
    - Revisar con Joshua si la fotografía del Guardabosque (PEG-REQ-17) debe ser obligatoria, porque las reglas la
     piden (supuesto S-11).

**Aceptación.**

- En PEG, la casilla 1 no ofrece «No aplica» y acepta «Obra en PROBOSQUE».
- No hay dos filas con el mismo número.
- No hay filas grises de casillas desactivadas en ningún programa.

**Pruebas.**

- `test_hu_1_1_documentos_formato.py`, ampliado en los seis programas.
- **Aviso para el Cierre:** se vuelve a extraer `herramientas/formulario_registro.json`.

### A-08 · El texto de cada requisito según el tipo de persona (HU-1.1, HU-8.1)

**Problema.** El punto 4 de CC (`CC-REQ-10`) enumera documentos de personas físicas, jurídico colectivas y núcleos
agrarios en un solo párrafo.

**Cambio.**

- Archivo nuevo `datos/textos_requisitos_persona.json`: por requisito y tipo de persona, el texto que corresponde.
  - Se redacta a partir del mismo numeral de las Reglas; **no se tocan `reglas/*.json`**.
  - Cada texto lleva el numeral y la línea de las Reglas.
  - Ejemplo: «Persona física: acreditar la propiedad o posesión del predio con escritura pública, certificado
    parcelario, contrato privado de compraventa… (8.1.1.2 fr. VII)».

- **Dónde se usa:**
  - el registro, que cambia el texto al cambiar el tipo de persona, con la recarga que ya existe;
  - la pestaña «Requisitos» y la pantalla «Validar»;
  - la ficha pública, en el filtro por perfil;
  - el PDF informativo de la Solicitud Única.

- Si un requisito no tiene texto por persona, se muestra el de las Reglas.
- Se cubren primero los requisitos que mezclan tipos de persona en los seis programas: propiedad, representación,
  actas y constancias.

**Aceptación.**

- En CC, con persona física, el punto 4 no menciona núcleo agrario, Comisariado ni Secretaría del Ayuntamiento.
- Con núcleo agrario, no menciona escritura ni compraventa.

**Pruebas.**

- `test_hu_1_1_textos_por_persona.py`: cada texto tiene numeral y cada requisito mixto tiene texto por persona.

### A-09 · Requisitos y validación: lo ya registrado no se pide otra vez; visor de archivos (HU-1.2, HU-1.4, P-70)

**Cambio.**

1. **Documentos que genera el sistema** (Solicitud Única, FO-PB-502, declaratoria):
    - se ligan solos a su requisito al registrar;
    - en «Requisitos» y «Validar» aparecen como «Generado por el sistema · Ver», sin «Revisar» y sin campo de
     archivo.

2. **Requisitos ya entregados en el registro** (estado «Entregado» con archivo, o «Obra en PROBOSQUE»):
    - en «Validar» solo se marcan «Cumple / Falta», sin volver a pedir archivo;
    - la ventanilla solo vuelve a subir un archivo si la Dirección lo marcó como faltante.

3. **No aplica.** Los requisitos que no aplican al perfil no se listan (punto 18).

4. **Visor de archivos.**
    - En «Requisitos», «Validar» y «Documentos», el enlace «ver archivo» abre el visor en la misma página (PDF, imagen
     o polígono). Se reusa `visor_archivos.js`.

    - El visor de polígonos lleva el mismo mapa base que el resto del sistema.
    - Si el visor no puede mostrar un tipo de archivo, ofrece «Descargar».

**Aceptación.**

- En un expediente de PEG, PEG-REQ-01 aparece como generado y se puede guardar la revisión sin archivo.
- En «Validar», todos los documentos se abren en el visor.

**Pruebas.**

- `test_hu_1_4_generados_y_visor.py`.
- `e2e/test_recorrido_hu_1_1_visor.py`, ampliado a «Validar».

### A-10 · Avisos de error: solo el flotante, foco en orden y sin barra de desplazamiento (transversal)

**Cambio.**

1. **Se quita el recuadro rojo de arriba** del registro («No se pudo completar el registro…»). Lo mismo en las demás
    pantallas de A que lo tengan. Queda el aviso flotante, con la lista de errores **en el orden del formulario**; cada
    error es un enlace a su campo.

2. **Al registrar con errores:**
    - la página va al **primer** campo con error, en orden de arriba abajo;
    - el campo queda enfocado y resaltado;
    - «Siguiente error» del aviso lleva al siguiente.

3. **Al cerrar el aviso** ya no aparece por un instante la barra de desplazamiento. Probable causa: la animación de
    salida cambia el ancho o la altura del contenedor. Se corrige con un contenedor `position: fixed` y
    `overflow: hidden` durante la transición.

4. Los errores que no son de un campo (por ejemplo, «la Delegación no corresponde») se quedan en el aviso flotante.
    No vuelven a ponerse arriba.

**Aceptación.**

- Con tres errores (superficie, CURP y archivo), el foco va primero a la superficie y luego en ese orden.
- Al cerrar el aviso no cambia el ancho de la página: se mide `document.documentElement.clientWidth` antes y
  después.

**Pruebas.**

- `test_nucleo_mensajes_flotantes.py` y `e2e/test_recorrido_mensajes_foco.py`, ampliados.
- **Aviso para B:** quita los recuadros de sus propias plantillas (tarea B-12) usando el mismo aviso flotante, que
  ya existe.

### A-11 · Formatos oficiales en PDF en la ficha y en el histórico (HU-8.1, HU-8.2)

**Cambio.**

- Cada formato oficial (FO-PB-501-A, FO-PB-501-B, FO-PB-502 y la Solicitud de PEG) se guarda en
  `estaticos/formatos/2026/` como **PDF idéntico al DOCX oficial**, sin marcas ni textos agregados (supuesto S-7).

- En la columna derecha de la ficha («Documentos») y en el histórico, el enlace del formato pasa de «DOCX» a «PDF»
  con esa copia. No se cambia nada más de la ficha.

- El PDF informativo de T-04 («Solo informativo») se queda como está, en la sección 4.
- En `convocatorias_2026.json` cada formato lleva `ruta_local` y `formato: "PDF"`. El DOCX deja de enlazarse.

**Aceptación.**

- Ningún enlace de la ficha ni del histórico termina en `.docx`.
- Cada PDF abre con las mismas páginas que el formato oficial.

**Pruebas.**

- `test_hu_8_1.py`: sin enlaces `.docx` y cada `ruta_local` existe.

### A-12 · Histórico: columnas de beneficiarias que se entiendan (HU-8.2)

**Cambio (supuesto S-12).**

- **«Personas beneficiarias».** Un solo número, sin repetirlo junto a la barra.
- **«Solicitudes aprobadas».** La barra muestra beneficiarias entre solicitantes, con el texto «45 de 68 (66 %)».
  Sustituye a la comparación con «el programa con más beneficiarias del periodo», que no dice nada útil.

- **Ayuda.** Un ícono de ayuda en cada encabezado explica qué cuenta la columna.
- **Superficie en PEG:** «No aplica», en lugar de «0.00 ha».

**Aceptación.**

- En CC 2026 (muestra) se lee «45» y «45 de 68 (66 %)».
- En PEG, la superficie dice «No aplica».

**Pruebas.**

- `test_hu_8_2.py`, ampliado.

### A-13 · Tildes y ñ en las pantallas de A (transversal)

**Cambio.**

- Se corre `herramientas/revisar_textos.py --parte A` y se corrige cada texto visible que salga, en plantillas, datos
  y JavaScript de A.

- Los identificadores y las claves no se cambian (`anio`, `poligono`, etc.).

**Aceptación.** El revisor no reporta nada en las pantallas de A.

**Pruebas.** `test_textos_parte_a.py` corre el revisor y falla si hay hallazgos.

## 6. Parte B · Visita de campo, dictámenes, Comité y asignación

**Archivos de B (dueño exclusivo):**

- **Modelos y migraciones:** `nucleo/models.py`, `recepcion/models.py` y las migraciones nuevas de las dos apps.
- **Núcleo:**
  - vistas: `nucleo/views.py` (incluye `/campo/`, la bandeja y «Tomar»), `nucleo/urls.py`;
  - servicios: `nucleo/asignacion.py`, `recepcion/campo.py`, `recepcion/exportar_poligono.py`;
  - plantillas: `nucleo/templates/nucleo/campo_*.html`, `verificacion_*.html`, `bandeja.html`,
    `_tabla_bandeja.html`.

  - etiquetas de plantilla nuevas en `nucleo/templatetags/operacion_tags.py`.

- **Recepción:** `recepcion/templates/recepcion/expediente.html` (encabezado), `pestanas/ubicacion.html`,
  `_panel_visitas.html`.

- **Dictamen:** `dictamen/` completo.
- **Datos:** `datos/aplicabilidad_criterios.json`, `datos/dictamen.json`, `datos/asignacion.json`,
  `datos/tecnicos.json`, `datos/sistema.json`.

- **JavaScript y estilos:** `estaticos/js/campo_mapa.js`, `mapa_dictamen.js`, `mapa_poligono.js` y los nuevos
  `estaticos/css/operacion.css` y `estaticos/js/cola_asignacion.js`.

- **Demostración:** `nucleo/demo.py`, `dictamen/demo.py`.
- **Pruebas:** `test_hu_1_3*.py`, `test_hu_2_1.py`, `test_hu_2_2.py`, `test_hu_2_3.py`, `test_hu_8_5.py`,
  `test_hu_8_6.py`, `test_hu_8_10.py`, `e2e/test_recorrido_hu_2_*.py`, `e2e/test_recorrido_hu_8_6_campo.py`,
  `e2e/_flujo_operacion.py`.

- **Documentación de persistencia:** `sistema/docs/modelo_datos.md` y el diseño de persistencia y el modelo relacional
  (regenerados).

| # | Tarea | Anotaciones |
| --- | --- | --- |
| B-01 | El técnico usa el polígono que entrega la persona | 21 |
| B-02 | Corrección del polígono desde `/campo/` con su motivo | 28 |
| B-03 | «Ubicación» sin captura manual del polígono ni del resultado de la visita | 25 |
| B-04 | Mapa y archivos en el perfil del técnico; mapa base dentro de la política de uso | 27 |
| B-05 | Cola de asignación para técnicos y demás actores | 22 |
| B-06 | Criterios que se confirman en la visita y redacción sin ambigüedad | 30 |
| B-07 | Criterios que se resuelven solos con la base de datos | 30 |
| B-08 | Dictamen técnico: sin hectáreas si no hay superficie; sin filas «No aplica» | 12, 15, 18 |
| B-09 | Dictamen jurídico: propiedad dentro de la tabla, por programa, con datos ya registrados | 14, 15, 18, 31 |
| B-10 | Comité: campos explicados, asistentes en lista, votación predefinida y sesión inmediata | 16, 32 |
| B-11 | Botón «Expediente» con el estilo de PROBOSQUE | 26 |
| B-12 | Tildes, ñ y avisos en las pantallas de B | 23, 29 |

### B-01 · El técnico usa el polígono que entrega la persona (HU-1.3, HU-8.6)

**Problema.** En `/campo/` el polígono solo se captura tocando el mapa o con el GPS. No se puede partir del terreno
declarado, importar un archivo ni escribir coordenadas. Por eso no se puede reproducir el polígono de los datos de
prueba.

**Cambio.** En la sección «1. Levantamiento del polígono» se agregan tres opciones:

1. **«Usar el terreno declarado como base».** Copia los vértices del archivo que entregó la persona a la tabla, para
    que el técnico los ajuste en campo.

2. **«Importar archivo».** Admite GeoJSON, KML, Shapefile `.zip` y CSV de puntos (lat/lon o UTM 14N), con las mismas
    validaciones de `geometria.leer_archivo`.

3. **«Agregar coordenada».** Captura manual en grados decimales o UTM 14N.

El cierre de la visita valida igual que hoy: geometría, municipio, Delegación y superficie mínima. Los errores se
muestran junto al mapa y dicen qué vértice falla.

**Aceptación.**

- Con `terreno_declarado_amecameca.geojson` cargado en el registro, el botón llena la tabla.
- `puntos_visita_tecnica_amecameca.csv` importado cierra la visita con la superficie esperada.

**Pruebas.**

- `test_hu_8_6_importar_poligono.py`.
- `e2e/test_recorrido_hu_8_6_campo.py`, ampliado.

### B-02 · Corrección del polígono desde `/campo/` con su motivo (HU-1.3, HU-8.6, P-69)

**Cambio.**

- Si el expediente ya tiene polígono vigente, la visita muestra «Motivo de la corrección *», con opciones fijas y un
  texto: error de levantamiento, cambio de lindero, petición de la Dirección u otro (especifique).

- Si la corrección la pidió la Delegación o la Dirección, el motivo llega **precargado** desde esa solicitud.
- `recepcion/campo.py` pasa `motivo_cambio` a `registrar_resultado_visita`; el servicio no cambia.
- En la constancia de visita se anota «Corrección del polígono: &lt;motivo&gt;».

**Aceptación.**

- Una segunda visita sobre un expediente con polígono se cierra con su motivo.
- Sin motivo, el error sale junto al campo, ya no al final.

**Pruebas.**

- `test_hu_1_3_flujo_visita.py`, ampliado con la corrección.

### B-03 · «Ubicación» sin captura manual del polígono ni del resultado de la visita (HU-1.3)

**Cambio.**

- En `pestanas/ubicacion.html` se quitan dos tarjetas:
  - «3. Registrar resultado de la visita de campo», con su archivo de polígono y su minuta;
  - «Registrar polígono levantado en campo / Registrar cambio del polígono».

- La pestaña queda de consulta y asignación:
  - mapa con el polígono vigente, el terreno declarado y los anteriores;
  - técnico asignado o «en cola» (B-05) y estado de la visita;
  - constancia y archivos generados;
  - botón «Pedir corrección del polígono» con motivo, que asigna una visita nueva (B-02);
  - historial.

- Los permisos de cada acción se resuelven con las etiquetas nuevas de B (`operacion_tags`), sin tocar
  `recepcion/views.py`.

- **Aviso para el Cierre:** las vistas y rutas `resultado_visita` y `poligono` de `recepcion/views.py` y
  `recepcion/urls.py` (de A) dejan de usarse y se quitan en C-01.

**Aceptación.** Desde «Ubicación» ya no hay forma de subir ni dibujar un polígono, y la visita solo la cierra el
técnico en `/campo/`.

**Pruebas.**

- Las funciones `test_hu_1_3_*` de `e2e/test_recorridos.py` se reescriben con `/campo/`.

### B-04 · Mapa y archivos en el perfil del técnico; mapa base dentro de la política de uso (HU-8.6, P-72)

**Cambio.**

1. **Reproducir el error 404** con el caso exacto: usuario, folio y visita.
    - Se revisa primero la visita reasignada (el técnico anterior pierde el acceso).
    - Después, las peticiones al servidor de teselas.
    - Se registra la causa como problema en `parte_B.md`.

2. **Una visita cerrada muestra:**
    - el mapa (solo lectura) con el polígono levantado y el terreno declarado;
    - la tabla de coordenadas;
    - las fotos;
    - la constancia en PDF;
    - los archivos GeoJSON, KML y SHP, abiertos con el visor que ya existe.

3. **Acceso.**
    - El técnico solo ve sus visitas, también las cerradas.
    - Si la visita se le reasignó a otro técnico, la lista la muestra como «Reasignada» y sin enlace, en lugar de un
     404.

4. **Política del mapa base.**
    - La dirección de teselas ya es configurable (`MAPA_TESELAS_URL`).
    - Se documenta en `.env.ejemplo` que en producción se use un servidor propio o contratado, porque el servidor
     público de OpenStreetMap no permite uso intensivo y exige identificar la aplicación.

    - Se mantiene la atribución visible y no se descargan teselas en lote, lo que cumple la regla 10 de
     almacenamiento.

    - Si el servidor de teselas falla, el mapa sigue mostrando los polígonos sobre fondo liso, con el aviso «Mapa base
     no disponible».

**Aceptación.**

- `tec_amecameca` abre una visita cerrada y ve el mapa con el polígono.
- Ninguna visita de su lista lleva a un 404.

**Pruebas.**

- `test_hu_8_6.py`, ampliado (visita cerrada y reasignada).

### B-05 · Cola de asignación para técnicos y demás actores (HU-8.5, HU-8.6)

**Cambio (supuesto S-4).**

1. **Modo «cola» para la visita.** Al asignar la visita, la Delegación puede «Publicar en la cola de técnicos» en
    lugar de elegir a una persona.

    - La fecha y el lugar los propone la Delegación.
    - El técnico que toma la visita los confirma o los ajusta.

2. **Lo que ve el técnico.** En `/campo/` aparece «Visitas disponibles»: las de su Delegación y de los programas que
    atiende.

    - Están ordenadas por cercanía: distancia entre la cabecera de su **municipio base** y la del predio. Se usan los
     centroides de `municipios_edomex`, sin rastrear al técnico.

    - Con la misma distancia, se ordenan por fecha.
    - El técnico pulsa **«Tomar visita»**. La toma usa `select_for_update`: si dos la toman a la vez, solo uno la
     gana y el otro ve «Ya la tomó otra persona».

3. **Disponibilidad.** El técnico marca «Disponible / No disponible».
    - Un tope de visitas abiertas por persona (configurable en `asignacion.json`) oculta la cola a quien ya lo
     alcanzó.

    - La titular ve en su bandeja quién está disponible.

4. **Los demás actores.** El mismo modo «cola» existe para:
    - verificadores en `/verificacion/`, con la misma cercanía;
    - Dirección (validación y dictamen técnico);
    - Unidad Jurídica.

    En estos casos solo hay orden por plazo, sin distancia. El modo se elige por unidad y etapa en `asignacion.json`,
    que ya admite `cola` (`HU-8.5`).

5. **Modelo.**
    - `Tecnico.municipio_base`, `Tecnico.disponible` y `Tecnico.tope_visitas`, con migración.
    - Datos de demostración: municipio base para cada técnico de `tecnicos.json`.

6. **Bitácora.** Cada toma y cada liberación se registran con usuario, fecha y hora (`Evento` e historial).

**Aceptación.**

- Una visita publicada en cola aparece a `tec_amecameca` con su distancia.
- Al tomarla, desaparece para los demás y queda asignada con su historial.
- Un técnico «No disponible» no ve la cola.

**Pruebas.**

- `test_hu_8_5_cola.py`: concurrencia, tope, disponibilidad y orden.
- `e2e/test_recorrido_hu_8_6_campo.py`, ampliado.

### B-06 · Criterios que se confirman en la visita y redacción sin ambigüedad (HU-2.1, HU-8.6)

**Problema.** Algunos criterios del dictamen técnico solo se pueden saber en campo, por ejemplo en CC: que el predio
sea plantación o reforestación, con la densidad mínima y la edad. Hoy quien dictamina los marca a su criterio, y el
texto copiado de las Reglas, truncado, parece no pertenecer al programa.

**Cambio.**

1. En `aplicabilidad_criterios.json` cada criterio puede llevar:
    - `confirmar_en_campo: true`;
    - una **pregunta operativa**, clara y completa.

    Ejemplo para CC: «¿El predio es una plantación forestal comercial (maderable o navideña) o una reforestación, y no
    bosque natural?». El texto de las Reglas queda en un desplegable «Texto de las Reglas (numeral)».

2. **Partir los criterios compuestos.** El criterio 8.1.1.1 de CC se parte en tres:
    - tipo de cobertura y origen;
    - densidad mínima según la zona;
    - edad de 4 años o más.

    La superficie ya la resuelve el renglón automático.

3. **En `/campo/`**, la sección nueva «3. Confirmaciones de campo» lista esos criterios, con:
    - Sí / No / No se pudo verificar;
    - los datos medidos: densidad (%), edad estimada (años) y tipo de cobertura.

    Se guardan en `VisitaCampo`, con migración, y salen en la constancia.

4. **En el dictamen técnico:**
    - si el técnico confirmó «Sí», el criterio queda **Cumple (confirmado en la visita del &lt;fecha&gt; por &lt;técnico&gt;)**;
    - si marcó «No», o no lo confirmó, queda **No cumple** automáticamente, con esa evidencia. El dictamen no puede ser
     factible, como ya pasa con los automáticos;

    - para cambiarlo hay que pedir una visita nueva.

5. **Redacción.** Se renombra «No aplica» como «No aplica a esta solicitud», con una ayuda corta.

6. **Alcance.** Se revisan los criterios de los seis programas para marcar los que se confirman en campo. PEG no
    tiene visita: sus criterios siguen en el dictamen.

**Aceptación.**

- En un expediente de CC con la visita confirmada, los tres criterios salen «Cumple» con la evidencia.
- Con «No» en densidad, el dictamen factible se rechaza.

**Pruebas.**

- `test_hu_2_1_confirmaciones_campo.py`.
- `test_hu_8_6.py`, ampliado.

### B-07 · Criterios que se resuelven solos con la base de datos (HU-2.1)

**Cambio.** Se agregan tipos automáticos a `evaluar_criterio_automatico`, con su evidencia escrita (supuesto S-6):

| Tipo nuevo | Cómo se resuelve | Ejemplos de criterio |
| --- | --- | --- |
| `cumplio_anteriores` | Expedientes de ejercicios anteriores con la misma CURP, RFC o predio: «Cumple» si todos quedaron concluidos sin incumplimiento ni reintegro pendiente; «No cumple» si alguno tuvo incumplimiento; «Sin antecedentes» si no hay ninguno. | CC 8.1.2 fr. II; equivalentes en los demás programas |
| `sin_otro_apoyo` | Ninguna solicitud aprobada o en ejecución de la misma persona o predio en otro programa del ejercicio | CC 8.1.2 fr. VI; PEG 8.1.2 b) |
| `refrendo_concluyo` | El expediente anterior del refrendo concluyó sus actividades | CC elegibilidad fr. X |
| `grupo_prioritario` | Los grupos marcados en el registro (mujeres, pueblo originario, etc.) | CC 8.1.2 fr. X; PEG a), g), i) |

- Las preferencias resueltas por la base aparecen como «automático» y no se capturan.
- Las que dependen de capas que el sistema no tiene (ANP, zonas urbanas, cuencas) siguen manuales, con la nota «Sin
  capa geográfica en el sistema».

**Aceptación.**

- En la demostración, un expediente de un refrendo con antecedente concluido sale «Cumple (automático)», con el folio
  anterior en la evidencia.

**Pruebas.** `test_hu_2_1_automaticos_bd.py`.

### B-08 · Dictamen técnico: sin hectáreas si no hay superficie; sin filas «No aplica» (HU-2.1)

**Cambio.**

- Si el programa no usa superficie (`usa_superficie: false`, como PEG), o si el expediente no tiene polígono ni
  superficie factible, el campo «Superficie factible (ha)» **no se muestra** y el servidor no la pide.

- En el PDF del dictamen técnico no aparece la fila de superficie.
- Los criterios que no aplican al perfil ya se filtran. También se quitan los que quedaron solo «para consulta» sin
  captura, cuando no aportan nada al perfil (punto 18).

**Aceptación.**

- El dictamen técnico de PEG no tiene campo de hectáreas, ni en la pantalla ni en el PDF.

**Pruebas.** `test_hu_2_1.py`, ampliado.

### B-09 · Dictamen jurídico: propiedad dentro de la tabla, por programa, con datos ya registrados (HU-2.2, P-71)

**Cambio.** Se aplica la recomendación aceptada:

1. **Se quita la sección 2** («Propiedad o legal posesión del predio»). La revisión va dentro del renglón del
    documento de propiedad de la tabla 1, solo con lo que decide:

    - **Tipo de documento.** Solo las opciones del tipo de persona. Si el registro ya lo dice, viene **precargado** de
     la base.

    - **«¿Está a nombre del titular?» (Sí / No).**
    - **Superficie que ampara (ha).** Va con aviso automático si es menor que la del polígono vigente. **No aparece**
     en programas sin superficie (PEG).

    - **«Vigente hasta» y fecha del documento.** Solo si el tipo es constancia de posesión, usufructo o
     arrendamiento.

    - **El conflicto, como casilla** («Hay evidencia de conflicto…»), junto a la declaratoria de no litigio del mismo
     programa.

2. **Se quitan** «Número del documento», la fecha cuando no se usa y «A nombre de». El nombre del titular sale del
    expediente.

3. **Por programa.** `datos/dictamen.json` tiene, para cada uno de los seis programas:
    - el **fundamento** de sus Reglas, con numeral y línea. En PEG: 8.1.1.2 a) fr. II;
    - sus **requisitos de propiedad**. En PEG: `PEG-REQ-02`;
    - si pide superficie.

4. **Lo que no aplica no se muestra.**
    - Documentos legales en «No aplica»: fuera de la tabla.
    - Homonimias: sin sección si no hay coincidencias.

5. **Lo opcional se marca como opcional** en la pantalla: observaciones y fecha del documento cuando no es de
    vigencia.

**Aceptación.**

- **PEG:** la revisión cita PEG 8.1.1.2 a) fr. II, va en el renglón de PEG-REQ-02 y no pide hectáreas.
- **CC con persona física:** el tipo de documento no ofrece «Carpeta básica».
- **PDF:** el `DJ-…` sigue mostrando todo lo revisado.

**Pruebas.**

- `test_hu_2_2.py`, ampliado en los seis programas.
- `e2e/test_recorrido_hu_2_2.py`.

### B-10 · Comité: campos explicados, asistentes en lista, votación predefinida y sesión inmediata (HU-2.3, HU-8.10)

**Cambio.**

1. **«Ajuste del Comité».**
    - Cada campo lleva etiqueta visible y ayuda corta. «Lugar en el listado» quiere decir: «posición del expediente
     en el listado aprobado; 1 es el primero».

    - El listado (aprobado / lista de espera / no aprobado) y el «Motivo del ajuste» también se explican.
    - Lo mismo se hace con los demás números sin etiqueta de las pantallas del Comité, como presupuesto y capacidad.

2. **«Asistentes registrados».**
    - Es una lista: se agrega una persona eligiéndola de los integrantes de la sesión (Presidencia, Secretaría
     Técnica y Vocales), con su carácter.

    - Se puede quitar de la lista.
    - El quórum se calcula con la lista.

3. **«Sentido de la votación».** Opciones fijas:
    - aprobado por unanimidad;
    - aprobado por mayoría, con «a favor», «en contra» y «abstenciones» como números;
    - no aprobado.

    El acta y su PDF muestran lo elegido.

4. **Documentos de la convocatoria.** «Agregar documento» dice qué se adjunta normalmente: orden del día, listado
    propuesto y presentación. El orden del día y el listado los genera el sistema.

5. **Sesión inmediata (demostrativa)** (supuesto S-3).
    - Al crear la sesión, la opción «Sesión inmediata (solo demostración)» solo existe si la demostración está activa
     (`CARGAR_DEMO=1` o `datos/sistema.json`).

    - Permite enviar la convocatoria y registrar el acta en el mismo momento, sin la anticipación de las Reglas.
    - La sesión, el acta y su PDF quedan marcados **«Sesión demostrativa: no cumple la anticipación de las Reglas»**.
    - Con `DEBUG=False` y sin demostración, la opción no aparece y el servidor la rechaza.

**Aceptación.**

- Con la demostración activa, una sesión inmediata de PEG pasa de nueva a celebrada en una sola visita a la
  pantalla, y el folio queda «Aprobada».

- Sin demostración, la opción no existe.

**Pruebas.**

- `test_hu_2_3_sesion_inmediata.py`.
- `test_hu_2_3.py`, ampliado (asistentes y votación).

### B-11 · Botón «Expediente» con el estilo de PROBOSQUE (HU-8.8)

**Cambio.**

- El enlace al expediente digital del encabezado (`expediente.html`, línea 27) deja de ser
  `btn-outline-success btn-sm` con emoji.

- Pasa a ser un botón **grande**, con los colores de PROBOSQUE (verde institucional, texto claro y borde dorado al
  pasar el cursor):

  - ícono SVG de carpeta, que va en `estaticos/`, sin emoji;
  - texto «Expediente digital»;
  - una línea chica: «Ver por etapas y descargar ZIP».

- El estilo va en `estaticos/css/operacion.css`.

**Aceptación.**

- El botón se ve con el tamaño de un botón principal, en escritorio y en celular.
- Sigue pasando `data-prueba="icono-expediente-digital"`.

**Pruebas.** `test_hu_8_8.py`, ampliado.

### B-12 · Tildes, ñ y avisos en las pantallas de B (transversal)

**Cambio.**

- Se corre `herramientas/revisar_textos.py --parte B` y se corrige cada texto visible de B.
- Se quitan los recuadros rojos de arriba en las plantillas de B (por ejemplo, `errores-poligono` de «Ubicación», que
  desaparece con B-03, y los del dictamen y el Comité). Se usa el aviso flotante que ya existe, con foco en el primer
  campo.

**Aceptación.**

- El revisor no reporta nada en las pantallas de B.
- No quedan recuadros de error arriba de los formularios de B.

**Pruebas.** `test_textos_parte_b.py`.

## 7. Cierre · Después de unir A y B

| # | Tarea | Anotaciones |
| --- | --- | --- |
| C-01 | Unir las partes, quitar lo que quedó sin uso y correr la batería completa de día | — |
| C-02 | Bitácora, avance, especificación, manual, guía de inicio y README | — |
| C-03 | Flujos de prueba extendidos para los seis programas | 15, 16, 21, flujos |
| C-04 | Comprobación automática de que cada guía se puede seguir sin fallar | flujos |
| C-05 | Datos de prueba regenerados | 21 |

### C-01 · Unir y limpiar

- Unir las ramas de A y B; con las reglas de la sección 3 no debe haber conflictos.
- Quitar de `recepcion/views.py` y `recepcion/urls.py` las vistas que B dejó sin uso: `resultado_visita`, `poligono`
  y `subir_terreno`, si ya no se usa. Quitar también sus pruebas.

- Correr la batería completa **de día**, `makemigrations --check` y `revisar_textos.py --todo`.

### C-02 · Documentos compartidos

- Pasar los renglones de `parte_A.md` y `parte_B.md` a `BITACORA.md` y a `AVANCE.md`, y borrar los archivos de parte.
- Especificación: `especificacion/modelo.json`, la propuesta con `actualizar_propuesta.py` y `CAMBIOS_HU.md`, para las
  historias que cambian criterios de aceptación:

  - HU-1.1: municipios, refrendo y textos por persona;
  - HU-1.3 y HU-8.6: visita y cola;
  - HU-1.4: generados;
  - HU-2.1: confirmaciones y automáticos;
  - HU-2.2: propiedad;
  - HU-2.3 y HU-8.10: Comité;
  - HU-8.5: cola.

- Manual de usuario, guía de inicio, `sistema/README.md` y capturas de las pantallas que cambiaron.

### C-03 · Flujos de prueba extendidos (guías de llenado de los seis programas)

Las guías se regeneran con `herramientas/generar_datos_prueba_programas.py`. Cambian así:

1. **Un solo folio de principio a fin.**
    - Con la sesión inmediata (B-10), el folio que se registra en el paso 1 recorre visita, dictámenes, Comité,
     publicación, notificación, contrato, firma, pagos, ejecución, verificación o reportes, y cierre.

    - Se deja de saltar a folios de la demostración (anotación 16, generalizada a los seis programas).
    - Donde un paso depende del calendario (vigencia de un vale, plazo de firma, reporte mensual), la guía dice cómo
     adelantar el reloj de la demostración (`nucleo.reloj`). Si no se puede, conserva un folio de la demostración
     como **alternativa** y lo marca así.

2. **Cada actor, campo por campo.** Para cada pantalla de cada actor, una tabla igual a la del registro:
    - campo;
    - si es obligatorio u opcional;
    - valor por capturar;
    - archivo por subir (ruta exacta de la carpeta);
    - resultado esperado.

    Cubre ventanilla, técnico, Dirección (validación y dictamen técnico), Unidad Jurídica, Secretaría Técnica del
    Comité, Delegación (notificación, firma, vales), Finanzas o Fiduciaria, persona beneficiaria (portal), verificador
    y cierre.

    Hoy las guías dicen qué hacer, pero no qué llenar, en validación, dictámenes, Comité, contrato, pagos y
    verificación.

3. **PEG, paso 7 (dictamen jurídico):**
    - los datos del documento de propiedad (PEG-REQ-02) que se verán precargados;
    - qué es obligatorio y qué es opcional;
    - que no hay campo de hectáreas.

4. **PEG, paso 8 (Comité).** Todos los datos de la sesión:
    - tipo y carácter;
    - lugar;
    - orden del día;
    - documentos por adjuntar, con archivos nuevos en `PEG/05_comite/`;
    - asistentes elegidos de la lista;
    - sentido de la votación;
    - autorización de publicación.

    Usa la sesión inmediata.

5. **El polígono que entrega la persona** (anotación 21).
    - Va en `01_registro/` con su número de casilla (o «Polígono del predio»), en los programas que usan polígono.
    - El paso del técnico usa «Usar el terreno declarado como base» o importa `puntos_visita_tecnica_<mun>.csv`.

6. **Pasos de la visita.** Se quitan los de «Ubicación → resultado de la visita» (P-75) y se describen los de
    `/campo/`, con la cola (B-05) y las confirmaciones de campo (B-06).

7. **Requisitos que no aplican.** No se listan.

8. **Requisito 1 de PEG.** Se explica: «PEG-REQ-01 la genera el sistema; no se sube».

9. **Tramo 2.** Usa el buscador de Delegación (A-05).

### C-04 · Que la guía no falle

- **Orden del formulario.** Volver a extraer el orden del formulario (`MODO=extraer` de
  `revisar_formulario_registro.py`) y comprobar cada guía (`MODO=validar`).

- **Recorridos automáticos.** Los seis `e2e/test_flujo_completo_<prog>.py` siguen **exactamente** la guía nueva:
  leen los mismos valores de `datos_captura.json` y los mismos archivos, hasta el cierre.

- **Requisito para entregar.** La guía no se entrega si su recorrido no pasa completo, de día.

### C-05 · Datos de prueba

Archivos nuevos por programa:

- el polígono de la persona en `01_registro/`;
- los documentos de la sesión del Comité (`05_comite/`);
- el CSV de puntos para importar en `/campo/`;
- los archivos de las etapas que hoy no tienen uno.

Al terminar, `MODO=validar` debe dar 6/6, y se actualiza `datos_prueba_programas/README.md`.

## 8. Supuestos por confirmar con Joshua (Paso 0)

| # | Supuesto | Propuesta |
| --- | --- | --- |
| S-1 | Catálogo de colonias | Catálogo de asentamientos de Correos de México (SEPOMEX) para los códigos postales de 50000 a 57999, copiado como JSON en `datos/` (pocos cientos de kB). Con la opción «Otra (escribir)». |
| S-2 | Predio de otra Delegación | La ventanilla no lo registra; el buscador dice qué Delegación le toca. |
| S-3 | Sesión inmediata | Solo con la demostración activa, marcada en la sesión, el acta y el PDF. Nunca en producción. |
| S-4 | Cola de asignación | Cercanía entre el municipio base del técnico y el del predio, por centroides; sin GPS en tiempo real. Disponibilidad marcada por la persona, con un tope de visitas abiertas. Mismo modo para verificadores, Dirección y Jurídica, ordenado por plazo. |
| S-5 | Criterios que se confirman en campo | Se marcan por programa en `aplicabilidad_criterios.json`. Un «No» o la falta de confirmación es «No cumple» automático. |
| S-6 | Criterios automáticos de la base | «Cumplió en ejercicios anteriores», «sin otro apoyo», «refrendo concluido» y grupos prioritarios. Sin capas de ANP ni de zonas urbanas: esos criterios siguen manuales. |
| S-7 | Formatos en PDF | PDF fiel del DOCX oficial (conversión sin cambios), guardado en el sistema. El DOCX deja de enlazarse. |
| S-8 | Casillas «No tiene…» | El campo queda opcional; si va vacío, el FO-PB-502 imprime lo mismo que hoy. |
| S-9 | PEG casilla 1 | Obligatoria. «Obra en PROBOSQUE» se admite siempre, porque la regla lo da por cumplido. |
| S-10 | Subnumeración | Casilla.orden (3.1, 3.2…) en el orden en que la casilla enumera los documentos. |
| S-11 | Fotografía del Guardabosque | Las Reglas la piden; propuesta: obligatoria. Hoy es opcional. |
| S-12 | Histórico | «Personas beneficiarias» y «Solicitudes aprobadas (beneficiarias / solicitantes)»; superficie «No aplica» en PEG. |

## 9. Dónde quedó cada anotación

| # | Anotación (resumida) | Tarea |
| --- | --- | --- |
| 1 | Histórico: columnas de beneficiarias y proporción no se entienden | A-12 |
| 2 | PEG: no se sabe qué datos del solicitante son obligatorios | A-01 |
| 3 | PEG: «Usar sugerencia» no se explica y no hace nada | A-02 |
| 4 | PEG: colonia o localidad del Guardabosque como lista | A-03 |
| 5 | Folio del predio solo si «Es refrendo» | A-04 |
| 6 | Municipios limitados a la Delegación | A-05 |
| 7 | PEG: texto que depende de un punto solo si se marca | A-06 |
| 8 | PEG: ¿hace falta el requisito 1? Agregarlo a la guía o explicar | A-07, C-03 |
| 9 | PEG: números de casilla repetidos | A-07 |
| 10 | Visor de archivos en la revisión | A-09 |
| 11 | PEG-REQ-01 pide archivo y no deja guardar; no mostrar lo ya registrado | A-09 |
| 12 | PEG: sin polígono ni superficie, sin campo de hectáreas | B-08 |
| 13 | PEG casilla 1 obligatoria u «Obra en PROBOSQUE», nunca «No aplica» | A-07 |
| 14 | Dictamen jurídico de PEG: citar sus Reglas, ligar PEG-REQ-02 y sin superficie | B-09 |
| 15 | Guía de PEG, paso 7: datos de propiedad, opcionales y sin hectáreas | B-09, C-03 |
| 16 | Guía de PEG, paso 8: archivos y datos, asistentes en lista, votación fija, sesión inmediata | B-10, C-03 |
| 17 | Casillas «No tiene…» → campo opcional | A-01 |
| 18 | Si no aplica, quitarlo | A-07, A-09, B-08, B-09 |
| 19 | Texto del requisito según el tipo de persona | A-08 |
| 20 | Convocatorias: PDF de cada formato en lugar del DOCX | A-11 |
| 21 | Faltan los polígonos que entrega la persona; problemas al validar el polígono | B-01, C-03, C-05 |
| 22 | Cola de asignación para técnicos y demás actores | B-05 |
| 23 | Quitar el aviso de arriba; foco en el campo, en orden | A-10, B-12 |
| 24 | Barra de desplazamiento al cerrar el aviso | A-10 |
| 25 | «Ubicación» ya no registra el polígono levantado | B-03 |
| 26 | Botón «Expediente» con estilo de PROBOSQUE y más grande | B-11 |
| 27 | Mapa del técnico con error 404 y política del mapa | B-04 |
| 28 | El técnico no puede corregir el polígono (falta el motivo) | B-02 |
| 29 | Tildes y ñ en todos los textos | P0-3, A-13, B-12 |
| 30 | Criterios confirmados en la visita y automáticos con la base | B-06, B-07 |
| 31 | Dictamen jurídico: solo lo importante y datos de la base | B-09 |
| 32 | Ajuste del Comité: explicar los campos | B-10 |
| 33 | Flujos más extensos, por actor, con documentos y sin fallas | C-03, C-04, C-05 |
