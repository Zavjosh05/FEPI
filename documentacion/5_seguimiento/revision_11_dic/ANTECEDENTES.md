# Revisión de la interfaz, del funcionamiento y de la facilidad de uso · 11 de diciembre de 2026

**Rama revisada:** `mejoras-operacion` en `8c1eb9d` (G-22) · **Alcance:** Sistema de programas (`sistema/`); la Calculadora
solo como enlace · **Qué es este documento:** el registro de lo que se encontró y el **plan** para arreglarlo. No se
corrigió nada: cada arreglo queda descrito con su causa, los archivos que toca y la prueba que lo cubrirá, para hacerlo
después, uno por uno, con su commit y su renglón en la bitácora.

Contenido:

1. Cómo se revisó
2. Resumen
3. Errores encontrados (`RU-01` a `RU-21`)
4. Plan de arreglos
5. Cómo se llevan hoy los procesos y por qué cuesta seguirlos
6. Propuestas para que el uso sea más intuitivo (`PX-01` a `PX-12`)
7. Decisiones que se necesitan de Joshua o del cliente

---

## 1. Cómo se revisó

- **Copia aparte del sistema.** Se levantó una pila de Docker propia (`-p probosque_rev`, puerto 8090, con su base y sus
  archivos) para no tocar la base de demostración de `probosque` (puerto 8080). La imagen se reconstruyó con el código
  de la rama; `cargar_demo` dejó los mismos datos de la demostración.
- **Rastreo de todas las pantallas por rol (solo lectura).** Un rastreador entró con 12 usuarios de demostración y como
  persona sin sesión, siguió cada enlace y cada `hx-get` de cada página (hasta 350 páginas por usuario, unas 2,700 en
  total) y anotó el código de respuesta, la página de origen del enlace y señales de error en el HTML (etiquetas de
  plantilla sin procesar, `None`, trazas, texto mal codificado).
- **Recorrido a mano en el navegador**, con atención a lo que cambia al usar un selector:
  - Registro de solicitud: los **6 programas × todos sus tipos de persona** (20 combinaciones), con «Es refrendo»,
    «Por medio de representante legal», calidad jurídica «Otro», código postal → colonias, municipio → Delegación, envío
    vacío y envío parcial.
  - Requisitos, Ubicación (asignar técnico / publicar en la cola), Validación de la Dirección (casillas «Faltante»),
    Dictamen técnico (criterios y resultado), Nueva sesión del Comité, Firma del contrato (autógrafa / e.firma, persona /
    representante), vista móvil del técnico de campo, portal de la persona beneficiaria (envío de reportes).
  - Tamaños de escritorio (1366 px), tableta (768 px) y teléfono (375 px).
- **Medición del «siguiente paso».** Para cada unidad se contó cuántos expedientes de su bandeja traen el botón de
  siguiente paso (`nucleo.pasos.siguiente_paso`).
- **Batería completa de pruebas** (`docker compose --profile pruebas run --rm pruebas`: rápidas, recorridos de
  navegador y migraciones). El resultado está al final de la sección 2.

## 2. Resumen

- **Lo que funciona bien.** Ningún error 500 propio del sistema en ~2,700 páginas (los tres 500 del registro del servidor
  ocurrieron cuando la base se reinició a media consulta). Los formularios dinámicos responden: cambiar programa, tipo de
  persona, modalidad, refrendo o representante vuelve a pintar el registro sin perder lo capturado; el CP llena las
  colonias; el municipio dice qué Delegación lo atiende; en la validación, marcar «Faltante» muestra la observación
  obligatoria; en la visita, «Publicar en la cola» oculta el técnico. Cada expediente de cada bandeja, salvo dos casos
  finales, trae su botón de siguiente paso. Las vistas se adaptan a tableta y teléfono.
- **Errores encontrados: 21.** Dos de prioridad **alta** (un tipo de persona que se registra sin documentos y un
  expediente que no puede salir de la Delegación), cinco **media** (enlaces que llevan a «No existe» o «Prohibido»,
  errores del registro que llegan por tandas, plazos vencidos que se ven como «por vencer») y catorce **baja** (textos,
  selectores que no se adaptan, datos que no se aprovechan, una carrera en dos pruebas).
- **Facilidad de uso.** El sistema cumple las reglas, pero obliga a cada persona a armar en su cabeza el trámite: el
  trabajo está repartido entre la tabla de la bandeja, los avisos plegados debajo y hasta 20 opciones de menú; la tabla
  no dice qué hacer con cada expediente; el expediente tiene 12 pestañas; el registro es una sola página de 81 campos.
  La sección 6 propone doce cambios, empezando por convertir la bandeja en una lista de tareas.
- **Batería de pruebas (11-dic-2026, con la revisión manual y el rastreo corriendo al mismo tiempo):** rápidas
  **975 aprobadas y 2 caídas** (el proceso de trabajo de pytest-xdist murió en `test_p_33_…` y en
  `test_nucleo_volumen_…`, las dos más pesadas; no fue una aserción); recorridos de navegador **66 aprobados y 2
  fallidos** (`test_guia_cc_…` y `test_guia_ps_…`, en el mismo punto); migraciones al día. **Repetidas solas, las cuatro
  pasan** (5 aprobadas en 10 min 42 s). Las dos de las guías son una carrera de la prueba (RU-21), no del sistema.

---

## 3. Errores encontrados

Severidad: **Alta** = deja un trámite sin salida o permite algo que las ROP no permiten; **Media** = lleva a una
pantalla de error o hace perder tiempo de forma repetida; **Baja** = texto, aspecto o ayuda que falta.

### Resumen

| ID | Sev. | Dónde | Qué pasa |
| --- | --- | --- | --- |
| RU-01 | Alta | Registro CC y PSAHEM | «Institución educativa…» pide 1 documento y «Dependencia de la Administración Pública…» ninguno |
| RU-02 | Alta | Requisitos (Delegación) | Un requisito «Generado por el sistema» queda «sin revisar», sin botón, y bloquea el envío |
| RU-03 | Media | Sesiones, avisos, cierre | Enlaces a expedientes que la unidad no puede abrir → «No existe el expediente» (404) |
| RU-04 | Media | Programación, Contratos, menú | Botones y enlaces visibles que terminan en «Prohibido» (403) |
| RU-05 | Media | Registro | Los errores llegan por tandas: 8, luego 27, luego los documentos |
| RU-06 | Media | Bandeja | Un plazo vencido se ve igual que uno vigente («Vence 30/10/2026») y el indicador «≤ 5 días» cuenta vencidos |
| RU-07 | Baja | Requisitos / siguiente paso | Mensajes contradictorios sobre el polígono y la visita; «Levantar polígono» lleva a una pantalla donde no se levanta |
| RU-08 | Baja | Registro PEG | Selectores con una sola opción no se eligen solos (tipo de persona, modalidad) |
| RU-09 | Baja | Registro PEG | La sección 7 se llama «… cita de visita técnica …» en un programa sin visita |
| RU-10 | Baja | Registro | El CP no llena el municipio del domicilio aunque el servidor lo devuelve |
| RU-11 | Baja | Registro | Campos sin etiqueta asociada (lectores de pantalla, foco del aviso de error) |
| RU-12 | Baja | Portal | «Periodo que reporta» no depende de «Qué envía»; ofrece meses fuera del contrato, futuros o ya entregados; «Plazos» muestra plazos ya cumplidos |
| RU-13 | Baja | Nueva sesión del Comité | «Recurso disponible» no depende de «Sesión inmediata»; la fecha no se marca obligatoria |
| RU-14 | Baja | Sesiones del Comité | Sesiones «Convocadas» con fecha pasada sin señal; sin filtros |
| RU-15 | Baja | Menú | «Pagos» aparece dos veces (administrador); el menú no se adapta a los programas de la unidad |
| RU-16 | Baja | Campo (técnico) | Visitas de corrección iguales a la original; pendientes y cerradas mezcladas |
| RU-17 | Baja | Validación (Dirección) | «Validar expediente» sigue activo con casillas «Faltante» marcadas |
| RU-18 | Baja | Firma del contrato | «Nombre de quien firma» no se llena al elegir «La persona beneficiaria» |
| RU-19 | Baja | Ubicación | El botón dice «Asignar visita de campo» también al publicar en la cola |
| RU-20 | Baja | Nginx | `/calculadora/` se sirve sin `charset` (la página lo declara; se ve bien en el navegador) |
| RU-21 | Baja | Pruebas (guías CC y PS) | Carrera tras «Guardar versión nueva»: el relevo a Jurídica empieza antes de terminar la redirección |

### Detalle

#### RU-01 · CC y PSAHEM registran «Institución educativa» y «Dependencia pública» casi sin documentos (Alta)

- **Cómo se ve.** Registro → Capturando Carbono (o PSAHEM) → Tipo de persona «Institución educativa, sociedad o
  asociación…»: la sección 6 muestra **1** documento (el convenio, CC-REQ-22). Con «Dependencia de la Administración
  Pública…» muestra **0**. Con persona física son 11 (20 requisitos en total contando los sin documento).
- **Por qué está mal.** CC 8.1.1.1 fr. VIII dice que esas instituciones reciben el apoyo «siempre y cuando … cubran los
  requisitos previamente señalados» y la fr. IX que las dependencias deben cumplir «los requisitos establecidos en las
  presentes Reglas» (texto de las ROP, líneas 4183–4192). Hoy la ventanilla emitiría acuse de recepción sin identificación,
  sin acreditación de propiedad y sin FO-PB-502.
- **Causa.** En `sistema/reglas/CC.json` y `PSA.json` los requisitos generales llevan
  `"tipos_persona": ["fisica", "juridica_colectiva", "nucleo_agrario"]`; los dos tipos nuevos no están en ninguno salvo
  el convenio. Conteo por tipo: CC 20/21/20/**1**/**0**, PSA 14/15/13/**1**/**0**.
- **Arreglo.** Agregar `institucion_educativa_o_osc` a los requisitos que aplican a persona jurídico colectiva (acta
  constitutiva, poder del representante, identificación del representante, RFC, comprobante de domicilio, FO-PB-502 del
  representante…) y `dependencia_publica` a los que apliquen a una dependencia (nombramiento o acreditación de quien la
  representa, documento de propiedad del predio). Lo que las ROP no precisen va a **Por decidir** con el cliente
  (sección 7). Correr `cargar_reglas` y regenerar la ficha pública (la Solicitud Única informativa por perfil usa los
  mismos datos).
- **Prueba.** `test_hu_1_1_cada_tipo_de_persona_tiene_requisitos_generales` en `pruebas/`: para cada programa y cada
  tipo de persona, al menos los requisitos marcados como generales; y un caso de registro de CC como institución
  educativa que pide el convenio **y** los del representante.
- **Archivos.** `reglas/CC.json`, `reglas/PSA.json`, `datos/textos_requisitos_persona.json` (texto por tipo de persona).

#### RU-02 · Un requisito «Generado por el sistema» bloquea el envío y no se puede revisar (Alta)

- **Cómo se ve.** `del_amecameca` → Los Ocotes (CC-2026-AME-0001) → Requisitos: CC-REQ-05 (FO-PB-502) dice
  «Generado por el sistema» con su botón «Ver», pero el recuadro de envío lo lista en «Requisitos sin revisar» y el botón
  «Enviar expediente digital a la Dirección» queda gris. La fila no tiene «Revisar», así que **el expediente no puede
  salir** de la Delegación aunque se revisen todos los demás.
- **Causa.** Dos reglas que no coinciden: `recepcion/views.py::_enriquecer_revision` quita el botón a toda fila generada
  (`not es_gen`), y `recepcion/servicios.py::problemas_para_enviar` cuenta como pendiente cualquier revisión en estado
  `pendiente`, sin excluir `claves_auto` (sí las excluye de «sin archivo»). La demostración (`nucleo/demo.py`, caso 1)
  deja así la fila; cualquier expediente creado antes de que un requisito pasara a «generado» queda igual.
- **Arreglo.** (a) En `problemas_para_enviar` y en `evaluar_para_validacion` (que ya lo hace) tratar como revisada una fila de `claves_auto`
  sin documento; (b) al registrar, dejar esas filas en `entregado` con «Generado por el sistema» como observación;
  (c) migración de datos que pase a `entregado` las filas generadas que sigan `pendiente`. Con (a) basta para destrabar;
  (b) y (c) dejan los datos coherentes para reportes y para el expediente digital.
- **Prueba.** `test_hu_1_2_requisito_generado_no_bloquea_envio`: expediente con todas las filas revisadas salvo la
  generada → `problemas_para_enviar` vacío y el botón activo.

#### RU-03 · Enlaces a expedientes que la unidad no puede abrir (Media)

- **Cómo se ve.** El enlace del folio lleva a «No existe el expediente o no pertenece a su unidad» (404):
  - `fiduciaria` → Bandeja → aviso «Acuerdos del Comité pendientes de cumplir» → folios de PSAHEM;
  - `dir_dpf` (solo PEG) → Sesiones del Comité → SO-CC-2026-02, SO-RHF-2026-06, SO-PSA-2026-03… → folios de otros
    programas (16 enlaces rotos);
  - `juridica` y `comite` → detalle de sesión de PSAHEM (`?pestana=dictamenes`) y Cierre del ejercicio
    (`/seguimiento/cierre/2/`, `/4/` → `?pestana=seguimiento`).
- **Causa.** `nucleo/models.py::expedientes_visibles` da a Jurídica, Comité, Finanzas y Fiduciaria solo los expedientes
  cuyo **estado actual** atienden o pueden consultar; cuando el expediente avanza deja de ser visible, pero las listas
  (acuerdos, sesiones, cierre) lo siguen enlazando. A `dir_dpf` se le muestran sesiones de programas que no son suyos.
  Además la vista responde 404 («no existe») cuando el motivo es de permiso.
- **Arreglo.**
  1. Un filtro de plantilla `{% enlace_expediente exp %}` que pinte el folio como enlace solo si
     `puede_ver_expediente(user, exp)`, y como texto con un ícono de candado y la leyenda «lo atiende <unidad>» si no.
     Usarlo en `dictamen/sesiones/detalle.html`, `dictamen/seguimiento/_acuerdos.html`,
     `dictamen/seguimiento/_panel_pendientes.html`, `seguimiento/cierre/detalle.html` y los paneles de la bandeja.
  2. Decidir (sección 7) si la Secretaría Técnica, Jurídica y la Fiduciaria deben **consultar** en solo lectura los
     expedientes de las sesiones y acuerdos en que intervinieron (propuesta: sí, añadiendo esa condición a
     `expedientes_visibles`).
  3. Filtrar «Sesiones del Comité» por los programas de la unidad para las Direcciones.
  4. En `recepcion/views.py` (línea 73) distinguir «no existe» (404) de «no le corresponde» (403 con la unidad que lo
     atiende).
- **Prueba.** Recorrer con el cliente de pruebas, por usuario de demostración, todas las páginas enlazadas desde su
  bandeja y menú y exigir 200 en cada enlace a expediente (`test_navegacion_sin_enlaces_rotos_por_rol`; es el rastreador
  de esta revisión convertido en prueba).

#### RU-04 · Botones visibles que terminan en «Prohibido» (Media)

- `/dictamen/sesiones/programacion/` muestra «Nueva sesión» a `dir_drff`, `dir_dpf`, `juridica` y `admin`; la vista
  responde 403 «La Secretaría Técnica prepara las sesiones».
- `/contrato/contratos/` muestra «Elaborar» a `juridica` y `admin` → 403 «El contrato lo elabora el área responsable…».
- `finanzas` → «Incumplimientos y reintegros» (`/seguimiento/incumplimientos/`) enlaza `/dictamen/incumplidas/` → 403
  «Catálogo de la Unidad Jurídica»; y desde «Cierre del ejercicio» enlaza expedientes de MFS que no puede abrir (RU-03).
- **Arreglo.** Mostrar cada botón solo si la misma comprobación de la vista lo permitiría (sacar la comprobación a una
  función `puede_<accion>(usuario)` y usarla en la vista y en la plantilla). Para el administrador sin unidad, mostrar la
  acción deshabilitada con la leyenda de quién la hace.
- **Prueba.** La de RU-03 cubre también los 403.

#### RU-05 · Los errores del registro llegan por tandas (Media)

- **Cómo se ve.** Registro vacío → «Hay 8 datos por corregir». Se corrigen los 8 → «Hay 27 datos por corregir» (FO-PB-502,
  calidad «Otro» sin especificar, segunda persona beneficiaria, declaratoria, aviso de privacidad, CURP con dígito
  verificador, desglose de superficie). Después vienen los documentos. En ventanilla, con la persona enfrente, son tres
  intentos de envío.
- **Causa.** `recepcion/views.py::registrar` valida los campos dinámicos y los documentos solo si `form.is_valid()`.
- **Arreglo.** Validar siempre las tres partes (formulario base, `formularios_dinamicos` y documentos) y devolver la
  unión en una sola respuesta (`_respuesta_errores_registro_ajax`), en el orden de la página. Además, validar en el
  navegador lo que no depende del servidor (obligatorios, CURP con su dígito verificador, superficie), al salir de cada
  campo.
- **Prueba.** `test_hu_1_1_registro_vacio_devuelve_todos_los_errores_de_una_vez` (cuenta los errores de cada parte).

#### RU-06 · Plazos vencidos que parecen vigentes (Media)

- **Cómo se ve.** Bandeja de `dir_drff`: «Vence 30/10/2026» en ámbar, igual que «Vence 13/11/2026», con fecha de hoy
  11/12/2026. El indicador «Plazos por vencer ≤ 5 DÍAS» dice 14 y su primer folio vence el 30/09/2026.
- **Causa.** `nucleo/templates/nucleo/_tabla_bandeja.html` (línea 23) no distingue vencido; el indicador cuenta
  `por_vencer.total`, que incluye vencidos (el panel «Por vencer» sí los marca en rojo).
- **Arreglo.** Usar en la tabla la misma `situacion` del panel: «Venció hace N días» en rojo, «Vence hoy», «Vence en N
  días hábiles» en ámbar. Partir el indicador en dos cifras: «Vencidos» y «Por vencer (≤ 5 días)».
- **Prueba.** Prueba de plantilla con un expediente vencido y otro por vencer.

#### RU-07 · Mensajes contradictorios sobre el polígono y la visita (Baja)

- En Requisitos de Los Ocotes, el recuadro azul dice «Puede enviar el expediente: el polígono se levanta después…» y,
  debajo, «Falta realizar la visita técnica de campo y emitir la Constancia… antes de enviar».
- El enlace «Levantar polígono» y el siguiente paso «Levantar polígono» (`recepcion/pasos.py`) llevan a Ubicación, donde
  desde B-03 ya no se levanta: solo se asigna técnico o se publica en la cola.
- **Arreglo.** Un solo mensaje según `exigir_visita_verificada` (`datos/formularios_programas.json`): «Antes de enviar
  falta la visita técnica: asígnela en Ubicación». Cambiar el texto del siguiente paso a «Asignar visita técnica» y, si ya
  hay visita abierta, «Esperar la visita de <técnico> (cita dd/mm)».

#### RU-08 · Selectores de una sola opción (Baja)

- PEG: «Tipo de persona» y «Modalidad» tienen una sola opción y quedan en «---------»; el envío marca «Este campo es
  obligatorio». La calidad jurídica sí se preselecciona cuando hay una.
- **Arreglo.** En `recepcion/forms.py`, si el `queryset` tiene un solo elemento, usarlo como `initial` (y en el
  `campos_registro` de HTMX al cambiar de programa).

#### RU-09 · Título de la sección 7 en PEG (Baja)

- Dice «Declaratoria oficial, cita de visita técnica y firma electrónica» aunque PEG omite la visita (matriz de pasos,
  paso 4). **Arreglo:** título según `cfg_programa` (sin «cita de visita técnica» si el programa no la usa). Revisar
  también que la leyenda «(supuesto sin anexo en Gaceta)» de la declaratoria de PEG deba verse en ventanilla.

#### RU-10 · El código postal no llena el municipio (Baja)

- `/recepcion/registrar/colonias/?cp=56900` devuelve `municipio: "Amecameca"`, pero
  `estaticos/js/registro_formulario.js::cargarColoniasParaCp` solo usa `colonias`. **Arreglo:** llenar
  `f502_dom_municipio` si está vacío (sin pisar lo escrito).

#### RU-11 · Campos sin etiqueta asociada (Baja)

- Sin `<label for>`: `seg_ben_nombre`, `seg_ben_primer_apellido`, `seg_ben_segundo_apellido`, `seg_ben_curp`,
  `f502_nombres`, `f502_primer_apellido`, `f502_telefono_celular`, `f502_correo` (y los del Comisariado). **Arreglo:**
  agregar `id` y `for` en `registrar.html`; el aviso flotante de errores podrá llevar el foco al campo por su etiqueta.

#### RU-12 · Portal: envío de reportes y plazos (Baja)

- «Periodo que reporta» se ve igual con «Acuse de recibo del depósito» o «Evidencia…»; lista de enero a diciembre,
  aunque el contrato es de junio, y meses ya entregados (el servidor rechaza con mensaje, pero se descubre al enviar).
- «Plazos» muestra «Vencimiento para liberar el recurso por falta de firma: 23/06/2026» con el contrato ya firmado y
  «Reporte mensual: 31/12/2026», que no es la fecha límite del próximo reporte (5.º día hábil del mes siguiente).
- **Arreglo.** Mostrar «Periodo» solo para `reporte_mensual` y listar solo los meses pendientes desde la firma; en
  «Plazos» dejar solo los que siguen abiertos y, para PEG, «Próximo reporte: diciembre 2026, entregar a más tardar el
  dd/01/2027».

#### RU-13 · Nueva sesión del Comité (Baja)

- «Recurso disponible ($)» solo sirve con «Sesión inmediata», pero está siempre activo; «Fecha y hora de la sesión» no
  lleva asterisco aunque es obligatoria si la sesión no es inmediata; nada cambia al pasar a «Sesión de seguimiento».
- **Arreglo.** `data-depende-campo` (el mismo mecanismo del registro) para recurso ↔ inmediata, y fecha obligatoria
  cuando no es inmediata.

#### RU-14 · Lista de sesiones del Comité (Baja)

- SO-PSA-2026-04 (04/09/2026), SO-RHF-2026-05 (17/11/2026) y otras siguen «Convocada» con fecha pasada, sin aviso.
- **Arreglo.** Etiqueta «Fecha pasada · falta registrar el acta» y filtros por programa, tipo y estado.

#### RU-15 · Menú (Baja)

- El administrador ve «Pagos» dos veces (solicitudes y revisión, `pagos/registro.py` líneas 256–257).
- La Dirección de Protección Forestal (solo PEG) ve «Vales» y «Firmas», que PEG no usa.
- **Arreglo.** Nombres distintos («Solicitudes de pago» y «Revisión de pagos») y ocultar opciones cuando ningún
  programa de la unidad las usa (ver PX-05).

#### RU-16 · Vista del técnico de campo (Baja)

- CC-2026-AME-0002 y CC-2026-AME-0003 aparecen dos veces, idénticas: una es la visita de corrección. Las visitas
  abiertas y las cerradas van en la misma lista.
- **Arreglo.** Rótulo «Corrección del polígono (motivo…)»; secciones «Por hacer» (con la cita más próxima arriba) y
  «Cerradas» (plegada).

#### RU-17 · Validación de la Dirección (Baja)

- Con casillas «Faltante» marcadas, «Validar expediente» sigue activo (el servidor lo rechaza después).
- **Arreglo.** Deshabilitar «Validar» si hay faltantes marcados y «Emitir aviso de faltantes» si no hay ninguno; un
  contador «N faltantes marcados» junto a los botones.

#### RU-18 · Firma del contrato (Baja)

- «Nombre de quien firma *» queda vacío con «La persona beneficiaria» marcada. **Arreglo:** llenarlo con el titular (o
  el representante registrado al elegir «Su representante»), editable.

#### RU-19 · Botón de la visita en la cola (Baja)

- Con «Publicar en la cola de técnicos», el botón sigue diciendo «Asignar visita de campo». **Arreglo:** «Publicar en la
  cola».

#### RU-20 · Juego de caracteres de la Calculadora (Baja)

- Nginx entrega `/calculadora/` con `Content-Type: text/html` sin `charset`. El HTML declara `utf-8` y el navegador lo
  muestra bien; otros clientes lo leen mal. **Arreglo:** `charset utf-8;` en `docker/nginx.conf`.

#### RU-21 · Carrera en las pruebas de las guías de CC y PS (Baja, solo pruebas)

- `pruebas/e2e/test_guia_cc.py` (paso 12) y `test_guia_ps.py` hacen clic en «Guardar versión nueva», toman `page.url`
  y llaman a `relevo("juridica")` sin esperar la redirección a `/contrato/modelos/<pk>/`; con el equipo cargado,
  `page.goto("/entrar/")` choca con esa navegación («interrupted by another navigation»). Pasan solas.
- **Arreglo.** Esperar la confirmación (`expect(...mensajes).to_contain_text(...)` o `page.wait_for_url("**/modelos/*/")`)
  antes de leer la URL y relevar; revisar el mismo patrón en las demás guías (es la familia de P-44 y P-90).

### Observaciones menores (sin ID, se atienden de paso)

- El borrador de un modelo de contrato muestra los marcadores `{{folio_contrato}}`, `{{persona}}`… Es intencional, pero
  conviene resaltarlos como «campos que llena el sistema» para que no parezcan un error.
- `conservar_formularios.js` guarda hasta 5 minutos en el navegador lo capturado en un envío fallido (CURP, archivos). En
  ventanilla con equipo compartido, borrar ese almacén al pulsar «Salir».

---

## 4. Plan de arreglos

Reglas de trabajo del proyecto que aplican: una tarea por arreglo (o por grupo pequeño de la misma pantalla), su prueba
con el ID de la historia, un commit al verificar, renglón en `BITACORA.md` (IDs `P-91` en adelante para los errores y
`D-` para las decisiones) y marca en `AVANCE.md`. Se trabaja en `mejoras-operacion` (o en `main` si para entonces ya se
unió) y la batería completa se corre una vez al cerrar cada bloque.

| Paso | Qué | IDs | Archivos principales | Verificación |
| --- | --- | --- | --- | --- |
| 0 | Registrar en la bitácora los hallazgos (P-91 a P-111) y el resultado de la batería del 11-dic | todos | `BITACORA.md`, `AVANCE.md` | — |
| 1 | Requisitos de los tipos de persona de CC y PSAHEM (con la respuesta del cliente para lo que las ROP no precisan) | RU-01 | `reglas/CC.json`, `reglas/PSA.json`, `datos/textos_requisitos_persona.json` | prueba nueva + recorrido de registro de CC como institución educativa |
| 2 | Requisitos generados que no bloquean el envío + migración de datos | RU-02 | `recepcion/servicios.py`, `recepcion/views.py`, migración en `recepcion`, `nucleo/demo.py` | prueba nueva; Los Ocotes se puede enviar al completar su revisión |
| 3 | Enlaces y botones según permiso; 403 con explicación | RU-03, RU-04 | etiqueta nueva en `nucleo/templatetags`, plantillas de sesiones, acuerdos, cierre, contratos y programación; `nucleo/models.py` si se aprueba la consulta en solo lectura | prueba de navegación por rol (sin 403/404 desde enlaces propios) |
| 4 | Registro: todos los errores en una vuelta y validación al salir de cada campo | RU-05 | `recepcion/views.py`, `recepcion/formularios_dinamicos.py`, `estaticos/js/registro_formulario.js` | prueba nueva + recorrido E2E del registro con errores |
| 5 | Plazos vencidos visibles en la bandeja | RU-06 | `_tabla_bandeja.html`, `bandeja.html`, `nucleo/views.py` | prueba de plantilla |
| 6 | Textos y ajustes del registro | RU-07 a RU-11 | `recepcion/pasos.py`, `pestanas/requisitos.html`, `recepcion/forms.py`, `registrar.html`, `registro_formulario.js` | pruebas rápidas de HU-1.1 y HU-1.2 + capturas |
| 7 | Portal, Comité, campo, validación, firma, menú, Nginx; carrera de las guías | RU-12 a RU-21 | plantillas de cada pantalla; `pagos/registro.py`; `docker/nginx.conf` | pruebas rápidas de cada HU + recorrido del portal |
| 8 | Repetir esta revisión (rastreador por rol + recorridos) y actualizar manual y guías de llenado donde cambie un texto | — | `MANUAL_DE_USUARIO.md`, guías de `datos_prueba_programas/` | rastreo sin 403/404/500 desde enlaces propios |

Los pasos 1 y 2 son los únicos que bloquean un trámite real; conviene hacerlos primero. El paso 1 espera la respuesta del
cliente solo para la parte que las ROP no detallan (qué documento acredita a quien representa a una dependencia).

---

## 5. Cómo se llevan hoy los procesos y por qué cuesta seguirlos

### 5.1 El trámite en cifras

- **15 pasos** con **9 tipos de actor** (Delegación, técnico de campo, Dirección, Unidad Jurídica, Secretaría Técnica del
  Comité, Administración y Finanzas, Vivero, Fiduciaria, persona beneficiaria; más verificador y titulares), **42
  estados** del trámite agrupados en **6 etapas**, y variantes por programa (PEG sin visita y con reportes mensuales,
  PSAHEM con cheque, PS y RHF con vale de planta, MFS con bitácora o auditoría).
- El expediente tiene **12 pestañas** (5 con candado al inicio) y varias acciones viven en **pantallas aparte**
  (Validar, Dictamen técnico, Dictamen jurídico, Firmar, Emitir vale, Preparar solicitud de pago…), cada una con su
  botón «Ver expediente» para volver.
- La barra superior de la Dirección tiene **5 menús desplegables y 19 opciones**; la de la Delegación, 4 menús y 12
  opciones (algunas de programas que la unidad no maneja).
- El registro en ventanilla es **una página de 81 campos visibles y unos 5,000 px de alto** (7 secciones), con datos
  que se piden dos veces (nombre completo y luego nombre y apellidos para el FO-PB-502; teléfono y correo dos veces).

### 5.2 Dónde se pierde la gente

1. **El trabajo del día está en tres lugares.** La Delegación de Amecameca tiene 4 expedientes «Por atender» en la
   tabla, pero además 9 notificaciones por entregar, 1 contrato por firmar y 1 reporte por revisar en avisos plegados
   **debajo** de la tabla, 6 plazos en otro indicador y 26 expedientes en «Todos los míos». La Dirección tiene 23 en la
   tabla, 14 plazos y 8 grupos de avisos (incluidas 10 ministraciones por solicitar). Nada indica qué hacer primero.
2. **La tabla no dice qué hacer.** Cada fila trae folio, predio, situación y plazo; el «Siguiente paso» (que el sistema
   ya calcula para casi todos los expedientes: 100 % en Delegación, Dirección, Finanzas, Vivero y Fiduciaria) solo
   aparece al abrir el expediente.
3. **El expediente se navega por pestañas técnicas, no por lo que toca.** La acción puede estar en la pestaña
   «Requisitos», en «Ubicación», en «Pagos» o en una pantalla aparte; los candados explican cuándo se abre una pestaña,
   no qué falta para llegar ahí.
4. **Al terminar un paso, el expediente desaparece.** Después de «Enviar a la Dirección» o «Registrar dictamen», la
   persona no ve a quién le tocó ni cuándo vence ese paso; para saber en qué va su solicitud tiene que buscarla en
   «Todos los míos» y leer el estado.
5. **Lenguaje de especificación en pantalla.** Se muestran claves y numerales (CC-REQ-05, FO-PB-501-A Apartado II, «ROP
   1.1, 4.1, 5 c) y 8.1.1.1 (tabla)», «R-1», «supuesto por confirmar», «Flujo alterno»). Son útiles como fundamento, pero
   compiten con la instrucción principal.
6. **Formularios que esperan al final para avisar.** El registro (errores por tandas, RU-05), el dictamen técnico (marcar
   «No cumple» no cambia nada en pantalla hasta enviar) y la validación (RU-17) no dan retroalimentación mientras se
   llenan.
7. **Plazos en varios idiomas.** «Vence», «por vencer», «≤ 5 días hábiles», «Plazo vencido sin dictamen», semáforo del
   monitoreo… con reglas distintas según la pantalla (RU-06).
8. **El portal de la persona beneficiaria cuenta la historia, no la tarea.** Muestra 20 acuses y plazos ya cumplidos; lo
   que la persona necesita es «su próximo reporte vence el …» y el botón para enviarlo.

---

## 6. Propuestas para que el uso sea más intuitivo

Ordenadas por impacto y esfuerzo. **Rápidas** (días) reutilizan lo que ya existe; **medianas** (1–2 semanas) cambian
una pantalla; **grandes** cambian la forma de navegar.

| ID | Propuesta | Esfuerzo | Problemas que resuelve |
| --- | --- | --- | --- |
| PX-01 | Bandeja como lista de tareas con «Qué sigue» | Mediana | 5.2-1, 5.2-2 |
| PX-02 | Panel «Lo que le toca» arriba del expediente | Rápida | 5.2-3 |
| PX-03 | Entrega visible al siguiente actor y vista «Enviados por mí» | Mediana | 5.2-4 |
| PX-04 | Registro por pasos (asistente) | Grande | 5.1, 5.2-6, RU-05 |
| PX-05 | Menú por rol y por programa | Rápida | 5.1, RU-15 |
| PX-06 | Lenguaje llano con fundamento plegable | Mediana | 5.2-5 |
| PX-07 | Retroalimentación en vivo en formularios de decisión | Rápida | 5.2-6 |
| PX-08 | Un solo semáforo de plazos | Rápida | 5.2-7, RU-06 |
| PX-09 | Expediente con menos pestañas | Mediana | 5.2-3 |
| PX-10 | Portal: «Lo que le toca» y acuses plegados | Rápida | 5.2-8, RU-12 |
| PX-11 | Mapa del trámite clicable y ayuda por rol | Mediana | 5.1 |
| PX-12 | Prueba de uso con personal real y medición | Rápida | todas |

### PX-01 · La bandeja como lista de tareas

- Agregar a cada fila una columna **«Qué sigue»** con el botón del siguiente paso (`nucleo.pasos.siguiente_paso`, que ya
  existe para cada módulo) y su plazo con semáforo. Un clic lleva directo a la pantalla de la acción.
- Llevar los avisos de abajo **a la misma lista** como tareas agrupadas: «Entregar notificación de resultado (9)»,
  «Solicitar ministración (10)», «Revisar reporte de Guardabosque (1)». Cada grupo se despliega en sus expedientes.
  Las pestañas superiores pasan a ser: **Para hoy** (vencidos y ≤ 5 días) · **Mis tareas** · **De mi unidad** ·
  **Enviados / en otra unidad** · **Buscar**.
- Orden por defecto: vencidos primero, luego por plazo; el titular ve además «Sin asignar».
- Esto no cambia reglas ni modelos: reorganiza lo que ya calculan `bandeja`, los paneles (`extensiones`) y `pasos`.

### PX-02 · «Lo que le toca» arriba del expediente

- Debajo del encabezado, un recuadro con **la acción de la unidad que mira** (texto del siguiente paso, por qué, plazo
  y botón), y si no le toca nada: «Ahora lo atiende <unidad> · <acción> · vence <fecha>». Hoy esa información está
  repartida entre el botón rojo, la píldora de estado y el riel.
- Las pestañas siguen ahí para consultar; el recuadro evita buscar dónde actuar.

### PX-03 · Entregas visibles entre actores

- Al terminar una acción, la confirmación dice **a quién pasó** y **qué hará**: «Enviado a la Dirección de
  Restauración y Fomento Forestal · le toca validar · plazo 10 días hábiles (vence 24/12)».
- Una vista **«Enviados por mí / en otra unidad»** en la bandeja con dónde está cada expediente que la unidad tocó y
  hace cuánto, para dar respuesta a la persona solicitante sin abrir uno por uno.
- En el riel de etapas, al pasar el cursor por cada etapa: quién la atiende y la fecha en que se cumplió.

### PX-04 · Registro por pasos

- Partir la página en **5 pasos con barra de avance**: 1) Programa y perfil (programa, tipo de persona, modalidad,
  refrendo, representante: lo que define el resto); 2) Persona solicitante (una sola captura de nombre, apellidos, CURP
  con sugerencias, contacto; el FO-PB-502 se arma con esos datos y solo pide lo que le falta); 3) Predio (municipio con
  su Delegación, superficie con su rango, mapa); 4) Documentos (solo los del perfil, arrastrar y soltar, «Faltante» con
  su plazo); 5) Revisión: resumen de todo, faltantes, declaratoria, e.firma y «Registrar y generar acuse».
- Cada paso se valida al pulsar «Siguiente» (resuelve RU-05) y se guarda como borrador en el servidor, para retomar si
  la persona regresa con un documento.
- Conserva el mismo `POST` final y las mismas validaciones del servidor: el cambio es de presentación.

### PX-05 · Menú por rol y por programa

- Mostrar solo las opciones que la unidad usa con sus programas (la DPF no ve «Vales» ni «Firmas»; la Delegación sin
  programas con planta no ve «Vales»).
- Dos bloques: **Trabajo** (Bandeja, Registrar, las 2–3 pantallas de lote que más usa la unidad: Notificaciones,
  Sesiones, Pagos…) y **Consultas** (listados, padrón, histórico, monitoreo). Nombres sin repetir (RU-15).

### PX-06 · Lenguaje llano con fundamento plegable

- La instrucción primero, en verbo y en palabras de la oficina: «Revise la identificación oficial (copia legible y
  vigente)». La clave (CC-REQ-06), el numeral de las ROP y el formato pasan a un ícono «ⓘ Fundamento» que se despliega.
- Quitar de la vista de operación las marcas internas («R-1», «supuesto por confirmar», «Flujo alterno», IDs de
  decisiones) o moverlas a la pestaña Trazabilidad.
- Un glosario corto enlazado desde los términos que más se confunden (Instancia Ejecutora, refrendo, ministración,
  constancia de visita, lista de espera).

### PX-07 · Retroalimentación en vivo

- **Dictamen técnico:** contador «12 de 22 criterios revisados · 1 no cumple» y, si hay algún «No cumple», aviso junto al
  resultado («Con criterios que no se cumplen el resultado debe ser No factible») y la nota del criterio obligatoria.
- **Validación:** botones que se activan según lo marcado (RU-17).
- **Registro y firma:** preseleccionar lo único posible (RU-08), llenar lo que ya se sabe (RU-10, RU-18) y avisar al
  salir de cada campo.

### PX-08 · Un solo semáforo de plazos

- Cuatro estados con el mismo color e icono en bandeja, expediente, avisos, monitoreo y portal: **Vencido** (rojo,
  «hace N días»), **Hoy**, **Por vencer** (≤ 5 días hábiles, ámbar), **En tiempo** (verde). Siempre en días hábiles
  cuando la regla es en días hábiles, con la fecha al pasar el cursor.

### PX-09 · Expediente con menos pestañas

- Agrupar las 12 pestañas en 6: **Resumen** (solicitud + lo que le toca + riel), **Documentos** (requisitos, documentos
  y acuses, expediente digital), **Predio y visita** (ubicación), **Dictamen y Comité**, **Contrato y pagos**,
  **Ejecución y seguimiento**; Bitácora y Trazabilidad en un menú «Historial».
- Ocultar (en vez de mostrar con candado) las pestañas de etapas a las que el expediente no ha llegado, o mostrarlas en
  el riel como etapas futuras.

### PX-10 · Portal de la persona beneficiaria

- Primera tarjeta: **«Lo que le toca»** (por ejemplo «Enviar el reporte de diciembre antes del 08/01/2027» con el botón
  para enviarlo) o «No tiene nada pendiente; su siguiente pago se solicita cuando…».
- Acuses y envíos en una sección plegada «Historial». Plazos solo los abiertos (RU-12).
- Textos en segunda persona y sin claves internas.

### PX-11 · Mapa del trámite y ayuda por rol

- Hacer clicable el riel de etapas: cada etapa abre su lista de pasos con quién los hace y en qué pantalla, marcando
  dónde va este expediente (la información ya está en `MATRIZ_PASOS_Y_ACTORES.md` y en `flujo_tramite.json`).
- Una «Guía de mi puesto» de una página por rol (Delegación, Dirección, Jurídica, Comité, Finanzas, Vivero, Fiduciaria,
  técnico, verificador) enlazada desde el menú del usuario, con sus 3–5 tareas típicas y dónde se hacen.
- Un recorrido guiado opcional la primera vez que entra cada rol.

### PX-12 · Probar con personal real y medir

- Prueba de uso con 2–3 personas por rol (Delegación, Dirección y Comité primero), con 4–5 tareas reales cada una
  («registre esta solicitud con un faltante», «¿qué tiene que hacer hoy?», «¿dónde está el folio X?»): tiempo, errores y
  dudas. Repetirla después de PX-01, PX-02 y PX-04 para comparar.
- Medir en el sistema el tiempo entre estados (ya hay historial) para encontrar dónde se atoran los expedientes.

### Orden sugerido

1. **Primero, lo rápido que más se nota:** PX-02, PX-08, PX-05, PX-07 y PX-10 (reutilizan lo existente).
2. **Luego, el cambio de fondo:** PX-01 y PX-03 (la bandeja como lista de tareas y las entregas visibles).
3. **Después:** PX-04 (registro por pasos), PX-09 (pestañas) y PX-06 (lenguaje), validados con PX-12.

---

## 7. Decisiones que se necesitan

| Tema | Pregunta | Para |
| --- | --- | --- |
| RU-01 | ¿Qué documentos acreditan a una dependencia pública y a quien la representa? ¿La institución educativa entrega los mismos que una persona jurídico colectiva más el convenio? | Cliente (PROBOSQUE) |
| RU-03 | ¿La Secretaría Técnica, Jurídica y la Fiduciaria pueden **consultar** en solo lectura los expedientes de las sesiones y acuerdos en que participaron? | Joshua / cliente |
| PX-01, PX-09 | ¿Se aprueba reorganizar la bandeja y las pestañas (cambia capturas, manual y guías de llenado)? | Joshua |
| PX-04 | ¿Registro por pasos con borrador guardado en el servidor? (cambia el recorrido de las guías de llenado y sus pruebas automáticas) | Joshua |
| PX-12 | ¿Hay acceso a personal de PROBOSQUE para una prueba de uso? | Cliente |

---

## 8. Segunda revisión independiente · 11 de diciembre de 2026

**Agente 2026-12-11 15:06** · Misma rama `mejoras-operacion`, mismo corte `8c1eb9d`. Esta sección amplía la
revisión anterior con **11 hallazgos (RU-22 a RU-32)**, ocho de prioridad alta y tres de prioridad media.
Algunos amplían el alcance de problemas ya conocidos. Solo se añadieron estas notas.

**Prioridad para la siguiente entrega.** Antes de reorganizar el menú, corregiría tres situaciones en las que
el sistema comunica un resultado equivocado a otra persona. Un acta con compromisos incumplidos puede habilitar
la solicitud de pago, un reporte en plazo puede quedar como no entregado y un expediente puede llegar a Dirección
sin acuse de recepción. También hay que resolver cómo iniciar la visita en RHF, PS y MFS. El problema de uso
más visible en los relevos es que la bandeja puede seguir mostrando al responsable de la etapa anterior.

**Por dónde empezar a leer.** La tabla 8.1 resume cada programa. La sección 8.2 documenta los casos y revisa
RU-01 a RU-21. La 8.3 distingue lo que prueban los recorridos. La 8.4 propone cómo guiar a cada persona con
el mismo folio y contrasta las doce propuestas anteriores. La 8.5 reúne las ejecuciones y el orden de trabajo.

### 8.1 Alcance y resultado por programa

Revisé las consultas públicas, el registro en ventanilla, las devoluciones, la asignación, la visita, los
dictámenes, el Comité, la formalización, los pagos, el portal, la verificación y el cierre. Crucé las historias,
las reglas y las decisiones de la bitácora con el código y las pruebas. Usé datos ficticios. No repetí
el rastreo de 2,700 páginas ni hice una prueba de uso con personal de PROBOSQUE.

Además de la batería del repositorio, ejecuté **21 comprobaciones temporales** con las herramientas de prueba
del sistema. Incluyeron envíos HTTP con el cliente de Django, recorridos por servicios y una medición en
Chromium. Las comprobaciones registran el comportamiento observado, incluidos los fallos que siguen abiertos.
No se suman a las pruebas aprobadas del proyecto.

- **Perfiles.** Revisé los requisitos aplicables en 92 cruces de tipo de persona y modalidad seleccionable
  del ejercicio 2026. Este conteo no incluye las variantes de representación y refrendo, ni significa que se
  hayan tramitado 92 solicitudes.
- **Registro.** Envié con el cliente de Django los datos de las seis guías de `datos_prueba_programas/`
  (`datos_captura.json`). Las seis obtuvieron acuse. Al dejar vacía la cita en los cinco programas con visita,
  ninguno creó una visita en cola.
  El registro promete que pasará a la cola (`recepcion/templates/recepcion/registrar.html:769`). La publicación
  desde «Ubicación» es otra acción. La confirmación debería decir «Falta programar la visita» y enlazar esa acción,
  o confirmar la publicación solo después de crearla.
- **Continuidad.** Las pruebas de servicios ejercitan el cierre de los seis programas. Los recorridos de interfaz
  cubren tramos diferentes. La tabla indica qué conviene comprobar en el siguiente ciclo con el mismo folio.

| Programa | Cruces | Qué reveló la revisión | Recorrido de interfaz que priorizaría |
| --- | ---: | --- | --- |
| CC · Capturando Carbono | 15 | La guía obtiene acuse y hay recorrido hasta el cierre. Cambiar el orden de la cita y la entrega del faltante deja pasar un expediente sin acuse. | Registrar con faltante, concertar visita, completar y exigir un solo acuse antes de enviar. Probar además un perfil institucional. |
| MFS · Manejo Forestal Sustentable | 45 | En ETF, la primera visita se presenta como corrección. La revisión del entregable de ejecución corresponde a Dirección. | Seguir ETF con su archivo y FSC sin él. Distinguir la visita inicial de la revisión posterior de la bitácora o el plan de auditoría. |
| PS · Plantaciones Sustentables | 9 | La guía trae el terreno y llega al cierre. Al omitir ese archivo opcional no se pudo programar la visita posterior. | Completar el terreno con el folio ya creado, llegar al vale, surtirlo parcialmente y comprobar el saldo antes del cierre. |
| RHF · Restauración Hidrológico-Forestal | 12 | La propia guía de modalidad dos deja el terreno sin adjuntar. Se obtuvo acuse, pero no se pudo asignar ni publicar la primera visita. | Continuar después del acuse y probar las dos ramas del vale. La modalidad uno no recibe planta (`contrato/planta.py::aplica`). |
| PSAHEM · `PSA` en el código | 10 | Comparte con CC el vacío de requisitos institucionales. La instrucción del Comité sí bloqueó la segunda solicitud cuando faltaba. | Seguir el mismo folio desde la recepción hasta la aceptación de Finanzas, remisión de Secretaría Técnica, emisión por la Fiduciaria, entrega del cheque y cierre. |
| PEG · Guardabosques | 1 | El registro omite la visita correctamente. Después de la firma se sugiere un oficio ajeno al programa y hay dos calendarios para el reporte. | Con el piloto desactivado, cubrir devolución, corrección y evaluación antes y después de la fecha límite. Mantener por separado la guía corta de demostración. |

### 8.2 Hallazgos reproducidos y comprobaciones para aceptar el arreglo

Las rutas de código parten de `sistema/`. **Alta** indica riesgo para el resultado del trámite o imposibilidad de
continuar por la vía mostrada. **Media** indica instrucciones, responsabilidades o evidencias inconsistentes.
Las referencias RU continúan la numeración del documento. No se han asentado como decisiones de la bitácora.

#### RU-22 · El acta dice «No cumplido» y el resultado general dice «Cumple» · Alta

- **Reproducción.** Con la primera ministración pagada o el cheque entregado, envié la comprobación y asigné
  un verificador. En la vista de verificación marqué **todos** los compromisos como «No cumplido», cada uno
  con motivo. Informé el total de la superficie aprobada, sobrevivencia de 90 % donde se pide y una foto.
- **Resultado.** En CC, PS, RHF y PSAHEM se guardaron los renglones negativos, pero el resultado general fue
  «Cumple» y el soporte de verificación de la segunda ministración fue positivo. En CC, PS y RHF el servicio de pagos aceptó
  la segunda solicitud y quedó **enviada**. En PSAHEM faltaba la instrucción del Comité. No se ejecutó ningún pago de esa
  segunda ministración. La observación de cada renglón quedó en el registro, pero faltó en el contenido del acta.
- **Causa y propuesta.** `ejecucion/verificador_campo.py:164–181,218–225,258–274` guarda la lista después de
  calcular el resultado y omite las notas del detalle del acta. `ejecucion/verificacion.py:242–256` decide con
  superficie, sobrevivencia e incidencias. Mostrar las discrepancias antes de confirmar, incluir sus motivos en el
  acta y pedir resolución expresa cuando un incumplimiento choque con el resultado. Acordar con PROBOSQUE qué
  compromisos condicionan el apoyo y qué tratamiento tiene cada uno. Evitar automatizar una sanción.
- **Prueba HU-8.7, HU-4.2 y HU-5.1.** Repetir en los cuatro programas y comparar lista, acta, resultado y soporte
  de pago. Una contradicción pendiente de resolver no debería presentarse como cumplimiento pleno. Conservar el
  caso válido de ajuste proporcional por superficie parcial.

#### RU-23 · PEG puede señalar incumplimiento mientras el plazo sigue abierto · Alta

Desactivé el modo piloto, simulé la firma el **16 de junio** y avancé el reloj al **2 de julio de 2026**.
Comprobé la siguiente secuencia para el reporte de junio del mismo expediente.

| Momento | Resultado observado |
| --- | --- |
| Antes del envío | El calendario del portal decía «Por entregar» hasta el **7 de julio**. La evaluación de Dirección ya decía «No entregó». |
| Dirección envía al CASPEG | El sistema incluyó a la persona como «No entregó». El portal todavía permitía capturar. |
| La persona entrega ese mismo día | Se guardó el reporte con acuse y `en_plazo=True`. La evaluación permaneció en «No entregó». |
| Delegación intenta revisarlo | «El periodo ya se evaluó». El soporte para la primera ministración continuó sin cumplirse. |

`ejecucion/obligaciones.py:41–75` usa el quinto día hábil del mes siguiente y `ejecucion/reportes.py:150–164,379–425`
usa el fin de mes. Hay dos pruebas verdes que sostienen comportamientos incompatibles, en
`test_hu_8_11_periodos_desde_firma_y_quinto_dia_habil` y `test_hu_4_3_queda_identificado_quien_no_entrego_su_reporte`.
El quinto día hábil es **un supuesto configurable** (`D-105`, `R-18`). Falta confirmar el calendario con el cliente.

**Propuesta y prueba HU-4.1, HU-4.3 y HU-8.11.** Usar una sola fecha para portal, ventanilla, monitoreo, evaluación
y acuse. Separar «Terminó el mes» de «Venció la entrega». Antes del límite, enviar al Comité únicamente casos
resueltos o esperar al corte según la decisión operativa. Simular fin de mes, primer día hábil, último día en
plazo y día posterior, con reportes ausentes y devueltos. Prever cómo rectificar un señalamiento ya enviado.

#### RU-24 · Si se programa primero la visita, completar el faltante ya no genera acuse · Alta

En CC registré la solicitud con `CC-REQ-10` faltante el 11 de diciembre, con límite el 18. Se emitió el aviso.
Programé la visita desde «Ubicación», adjunté el documento ese mismo día y cerré la visita verificada. El envío
a Dirección se aceptó con **cero acuses de recepción**. El acuse de envío corresponde a otra acción.

`recepcion/servicios.py:916–921,966–979` condiciona tanto la emisión como el bloqueo por falta de acuse al
estado `recibida`. Al concertar la cita ya es `visita_programada`. Aplicar la regla de documentación por
completar independientemente de la visita. **Prueba HU-1.1 a HU-1.3** con ambos órdenes de acciones, antes y
después del límite, incluida una repetición del guardado. Exigir un solo acuse válido para poder enviar.

#### RU-25 · El terreno opcional deja sin salida a PS y a la guía de RHF · Alta

Reproduje `P-89` en PS al omitir el polígono. En **RHF modalidad dos** bastó seguir `datos_captura.json` sin
modificarlo. En ambos casos obtuve acuse, pero tanto «Elegir a un técnico» como «Publicar en la cola» devolvieron
el aviso de falta de terreno y quedaron cero visitas. La pantalla no ofrece la carga posterior. En cambio, al
asignar durante el registro se permite la visita sin terreno (`recepcion/servicios.py:770–780`).
Véanse `recepcion/campo.py:251–260,794–798` y la plantilla `pestanas/ubicacion.html`.

Recomiendo la opción **a de P-89** para rescatar los folios existentes. Mostrar «Adjuntar terreno declarado»
cuando falta y permitir continuar con la cita desde ahí. Mantener separado el levantamiento oficial del técnico
(`D-145`). Confirmar con el cliente si se puede programar sin base previa y aplicar esa decisión en las tres
entradas. **Prueba HU-1.3 y HU-8.6** con y sin adjunto por ambas vías. Incluir MFS-FSC, Bosques de Agua y
Preservación de Reforestaciones como casos de riesgo por su configuración, todavía sin reproducción completa.

#### RU-26 · MFS-ETF pide justificar una corrección en la primera visita · Alta

Con la guía MFS y su ZIP `MFS-REQ-17`, el registro creó un polígono vigente sin visita previa. El siguiente paso
decía «Revisar requisitos». En «Ubicación» solo aparecía «Pedir corrección del polígono». Tanto la asignación
directa como la cola exigieron motivo de corrección. La persona tendría que declarar un cambio que no ocurrió.

`recepcion/servicios.py:505–507,625–647` llama a `registrar_poligono` al recibir el archivo.
`recepcion/campo.py:251–260` interpreta que ya hubo levantamiento. Distinguir el archivo declarado del polígono
verificado en campo según `D-72`. **Prueba HU-1.1, HU-1.3 y HU-8.6** con el ZIP entregado desde el inicio.
La primera visita debe permitir usarlo como base. Pedir motivo al sustituir el levantamiento verificado.

#### RU-27 · Una devolución por archivo ilegible se puede cerrar sin sustituirlo · Alta

Dirección devolvió el plano `CC-REQ-13` con la observación «Plano ilegible, sustituir». Después de notificar,
envié solo el estado «Entregado» desde la cuenta de Delegación. Se conservó el mismo `documento_id`, desapareció
el impedimento para reenviar y Dirección pudo validar el expediente. La nueva validación requirió una acción
humana. El servidor aceptó la corrección sin otra copia ni una explicación.

`recepcion/servicios.py:879–905,1698–1705` acepta el archivo anterior. Distinguir «Sustituir documento» de
«Aclarar información» en la observación y en la respuesta. Mostrar qué cambió antes de validar. En HU-1.4,
ampliar `pruebas/test_hu_1_4.py` con la misma copia, una nueva y una aclaración autorizada. La prueba de
reenvío actual siempre adjunta otra copia.

#### RU-28 · PEG recibe con acuse un mes anterior al contrato · Alta

Con la firma del 16 de junio y el piloto desactivado, el 2 de julio envié **mayo** por la opción de adjuntar
reporte mensual del portal. Hubo acuse y la Delegación pudo revisarlo. Al evaluar, Dirección recibió «Ese periodo
no lo reporta este Guardabosque». El alcance de RU-12 incluye la aceptación de datos que después se rechazan.

`ejecucion/comprobaciones.py:75,174–188` admite meses del ejercicio. `ejecucion/reportes.py:87–95,345` parte
del mes de firma. Usar los mismos periodos para archivo, formulario, recepción presencial y evaluación.
**Prueba HU-4.1, HU-4.3 y HU-8.11** con mes previo, mes de firma, futuro, ya enviado y devuelto. Verificar
en el servidor que un periodo ajeno al contrato no produzca registro ni acuse.

#### RU-29 · Al actualizar un reporte, el acuse sigue identificando el archivo anterior · Media

Capturé el reporte PEG de junio el 2 de julio y lo actualicé el día 3 antes de la revisión. Cambió la huella
SHA-256 del archivo. Se conservó la fecha inicial y el único acuse contenía los primeros 16 caracteres de la
huella anterior. La persona carece de comprobante de la versión que se va a revisar.

En `ejecucion/obligaciones.py:259–294` se actualiza el registro. El acuse se crea en el primer envío en
`ejecucion/comprobaciones.py`, antes de aplicar el cálculo del calendario. Conservar el primer comprobante y
agregar constancia de cada actualización con versión, fecha, huella y plazo aplicable. En
`pruebas/test_hu_8_11.py:76–86` ya se comprueba el historial. Añadir la comparación de cada adjunto con su
comprobante y distinguir la fecha de primera entrega de la última modificación.

#### RU-30 · El responsable de recepción oculta una validación sin asignar · Alta

Tomé un folio de CC como Delegación, completé los requisitos y lo envié a Dirección. Seguí viendo el folio
en «Mis pendientes» sin una acción siguiente. Dirección lo veía asignado a recepción y sin «Tomar». El titular
veía **cero** en «Sin asignar», aunque la consulta de la etapa de validación devolvía que nadie la había tomado.

`nucleo/views.py:579–588,616–624` cuenta cualquier asignación vigente y muestra una por expediente. Tomar
en cuenta expediente, etapa y unidad como ya se hace por etapa en `nucleo/avisos.py`. Revisar también los
estados que por omisión vuelven a recepción en `nucleo/asignacion.py:33–62`. **Prueba HU-8.5** con envío,
devolución y reenvío. Comparar los contadores, las filas y las acciones de ambas cuentas. Mantener el historial
y las asignaciones que sí pueden coexistir, como dictamen técnico y jurídico.

#### RU-31 · «Tomar» desaparece en pantallas pequeñas y reinicia la búsqueda en escritorio · Media

Medí la misma fila de la bandeja en Chromium. A 1366 px aparecía «Tomar». A 1199, 1024, 768 y 390 px se ocultó
toda la celda de asignación. Al volver a 1366 px filtré por CC, busqué «Predio» y pulsé «Tomar». Se perdieron
ambos filtros. En una bandeja de trabajo esto obliga a reconstruir la lista después de cada acción.

En `nucleo/templates/nucleo/_tabla_bandeja.html:25–55` la clase `d-none d-xl-table-cell` también oculta
los botones. El formulario vuelve a la bandeja general (`nucleo/views.py:704–718`). Conservar la acción junto
al folio en vista estrecha y restaurar la lista, página y orden dentro de la sesión sin exponer datos personales
en la URL. **Prueba HU-8.5** con teclado y pantalla táctil, comprobando que la tarea cambia de responsable.

#### RU-32 · PEG y MFS muestran tareas que quien las recibe no puede completar · Media

- **PEG.** Tras firmar, «Emitir el oficio de solicitud de pago» abrió una página con respuesta 200, sin ese
  formulario. PEG no usa oficio (`G-16`). `pagos/registro.py:68` sugiere la acción sin consultar
  `solicitudes.pide_oficio`. La prueba de HU-5.1 en `pruebas/test_cambios_procesos.py:769` comprueba que
  la sección esté oculta. Añadir que tampoco se recomiende. Indicar el comprobante de cuenta, el reporte o
  la intervención del CASPEG según lo pendiente y quién tiene la sesión.
- **MFS.** En un caso preparado con asignación manual por servicio tras la comprobación, el folio apareció
  en la lista del verificador de campo y el detalle abrió. Al consultar si podía registrar, el sistema contestó
  «La verificación la registra el área responsable». Es un riesgo de asignación, sin evidencia de que ocurra en
  todos los expedientes. Usar la configuración de `datos/ejecucion.json:321–335` al asignar y listar en
  `nucleo/asignacion.py` y `ejecucion/verificador_campo.py`. Probar HU-8.5 y HU-8.7 con el usuario que debe
  revisar el entregable y con el verificador que no interviene.

#### Contraste con los hallazgos de la primera revisión

- **RU-01 se confirma y puede impedir el envío.** De los 92 cruces, diez tienen uno o ningún requisito.
  Son las tres modalidades de CC y las dos de PSAHEM para ambos perfiles institucionales. En una prueba del
  servicio de CC con dependencia pública se emitió acuse con cero revisiones. Después apareció «El expediente
  no tiene requisitos que revisar». Antes de emitir un acuse, detectar la falta de configuración. Validar
  con el cliente los documentos de cada perfil y comprobar que coincidan ficha pública, registro y envío.
- **RU-02 necesita otro control.** El registro integrado ya marca los automáticos como entregados salvo
  faltante explícito (`recepcion/servicios.py:414–432`). Para un expediente con filas pendientes,
  `evaluar_para_validacion` comprueba primero el estado y después la falta de archivo (líneas 1575–1599).
  Reproduje «Sin revisar» para CC-REQ-02, 05 y 20. Corregir solo el envío trasladaría el problema a Dirección.
  Verificar que el documento se generó antes de regularizar un caso anterior. Evitar eximir en bloque
  `claves_auto`, que incluye condiciones sin archivo y puede incluir faltantes reales.
- **RU-03 y RU-04.** Filtrar las acciones por los permisos existentes. Mostrar el destino del trámite solo a
  quien ya puede conocerlo. Mantener la respuesta genérica cuando el folio queda fuera del ámbito de consulta.
  La ampliación de acceso de lectura queda sujeta a la decisión de la sección 7.
- **RU-05 a RU-07 y RU-12.** Agrupar los errores una vez elegido el perfil. Separar «Vencido» de «Por vencer».
  Elevaría la prioridad de visita y reportes por los efectos de RU-23, RU-25, RU-26 y RU-28.
- **RU-08 a RU-11, RU-13 a RU-19.** Conservar los ajustes de etiquetas, selección y acciones por contexto.
  En RU-15 distinguir la firma del contrato PEG, que sí requiere credencial, del oficio de pago que no aplica.
  En RU-17 indicar por qué se debe emitir el aviso y llevar el foco al primer faltante.
- **RU-20 y RU-21.** El juego de caracteres tiene menor impacto. La espera tras guardar un modelo sí afecta
  la confianza en las pruebas y también se necesita en la guía PEG. Los resultados están en 8.5.

Para el seguimiento, la tabla de la sección 3 clasifica **2 altas, 4 medias y 15 bajas**. El resumen de la
sección 2 dice 2, 5 y 14. Conservé los identificadores y las valoraciones originales al citarlos.

### 8.3 Qué demuestran las pruebas y dónde faltan controles

- **Conservar las pruebas de proceso.** `pruebas/test_sprint_3_recorrido_completo.py` sigue los seis programas por
  servicios hasta el padrón y el informe anual. Revisa orden de estados, importes, acuses y relevos. En PEG recorre
  las cuatro ministraciones con firma en junio. También cubre caminos de incumplimiento y reasignación. Es la
  evidencia más útil de continuidad del trámite en la lógica interna.
- **Delimitar los seis «flujos completos».** `pruebas/e2e/_flujo_ventanilla.py` comprueba errores de superficie,
  documentos inválidos, aviso sin acuse y entrega posterior. En el tramo 10, varias acciones ya se ejecutan con
  servicios. En `_flujo_operacion.py` se puede asignar con `permitir_sin_terreno=True`, se escriben los vértices
  directamente en el campo oculto y los dictámenes y la aprobación se registran con servicios. Después, en CC, PS,
  RHF y PSA se fuerza `comprobacion_enviada` con `update()`. Allí se abre la pantalla del verificador y se comprueba el
  folio. En MFS se omite ese tramo y en PEG se abre el monitoreo. El último tramo revisa el ZIP y los antecedentes.
  Ninguno de esos seis guiones exige que el folio termine en `ejercicio_cerrado`.
- **Distinguir las guías.** `pruebas/e2e/_guia.py::registrar` envía el primer formulario con el cliente de Django.
  Las guías de CC y PS sí comprueban el cierre del mismo folio después de los relevos por pantalla. PEG llega a la
  primera ministración por decisión `D-147`. CC y PS adjuntan el acta desde la cuenta de Delegación. No pasan
  por la lista del verificador de RU-22. Hay recorridos específicos para el vale de RHF y el cheque de PSAHEM.
  Falta enlazar en MFS, RHF y PSAHEM la captura y el cierre en un solo recorrido de interfaz por programa.
- **Probar que se encuentra la tarea.** En `pruebas/e2e/conftest.py` el navegador empieza con los avisos desplegados
  y muchos recorridos entran por URL directa. Hay una prueba específica de plegado. Añadir un recorrido por rol con
  preferencias nuevas, que parta de la bandeja, encuentre el folio y use los controles visibles. Exigir la acción
  correcta, el cambio persistido y la tarea visible al siguiente usuario. Un estado HTTP 200 por sí solo no basta.
- **Separar pruebas de texto y navegación.** `_sin_prohibidos` en `test_cierre_tecnico_interfaz.py` ignora
  respuestas distintas de 200 y recorre también combinaciones sin permiso. Sirve para detectar textos internos.
  Para RU-03 y RU-04, verificar aparte los enlaces que la pantalla ofrece de verdad y la respuesta esperada por
  rol. Comprobar también que una acción reservada siga protegida si alguien conoce la ruta.
- **Medir también el tiempo de respuesta.** En la repetición de volumen, la bandeja de Dirección mantuvo 42
  consultas y la de Delegación 25 al pasar de unas 36 solicitudes a 276. Es un buen control de consultas. En
  `nucleo/views.py:594–614` se carga la lista completa antes de paginar. Al añadir «Qué sigue», comprobar
  con datos representativos el tiempo de carga y las consultas por página para evitar una por cada folio.
- **Estabilizar sin ocultar fallos.** RU-21 también se reprodujo en `test_guia_peg.py`.
  Esperar el detalle de la nueva versión y su identificador antes del relevo. Separar volumen y barrido de textos de
  las pruebas paralelas si siguen cayendo, registrar tiempos y conservar el resultado del primer intento. Evitar
  pausas fijas y reintentos que conviertan un fallo en éxito silencioso.
- **Fechas y documentos.** Usar el reloj local controlado para registro, plazos y cambio de ejercicio. En
  `_guia.py` el marcador de hoy usa `date.today()`, mientras que el sistema valida en la zona de México.
  Comparar el contenido y la huella del documento vigente con su acuse, incluida una segunda versión. Conservar
  pruebas con PDF real para documentos decisivos. La batería normal sustituye parte del renderizado por PDF ligero.

### 8.4 Qué conservaría y qué cambiaría del plan anterior

**Primero corregiría las decisiones que ve la persona.** Un botón puede abrir una página válida y aun así
dar una instrucción imposible. Mostrar ese mismo botón en la bandeja multiplicaría el problema. Mediría si
la persona puede terminar la tarea, comprobar el resultado y reconocer a quién le corresponde el siguiente paso.

| Propuesta anterior | Recomendación de esta revisión |
| --- | --- |
| PX-01, PX-02 y PX-03 · Bandeja, expediente y entregas | Prioridad alta, en conjunto. Los tres lugares deben obtener del mismo cálculo la tarea, el responsable, el requisito que impide avanzar, el plazo y la acción disponible. Mostrar «Esperar» o «Falta asignar» cuando proceda. Si hay dos trabajos independientes, como los dictámenes, mostrar ambos con su propio estado. |
| PX-04 · Registro | Separar la navegación por pasos del guardado de borradores. Primero agrupar la captura, validar por sección y permitir volver sin perder adjuntos. Antes de cambiar de perfil, indicar qué documentos dejan de aplicar. Distinguir un error de captura de un faltante que sí permite registrar con aviso. El borrador en servidor necesita decisiones de acceso, vigencia y eliminación. Guardar la firma para el envío final. |
| PX-05, PX-06 y PX-07 · Menú, textos y decisiones | Conservar «Firmas» para quien registra o vigila la firma de PEG (`contrato/vistas/firma.py:18–40`). Ocultar «Vales» donde no aplica. Usar el verbo de la tarea y dejar el fundamento a un clic. Separar impedimentos de preferencias y puntos en el dictamen. Un «No» de priorización no equivale a inelegibilidad (`D-73`, `dictamen/tecnico.py`). |
| PX-08 y PX-10 · Plazos y portal | Antes de unificar colores, unificar fechas y estados. Dar una entrada por obligación, con opciones «Adjuntar archivo» o «Llenar aquí» dentro de ella. Distinguir «Recibido», «En revisión», «Devuelto» y «Aceptado». Mostrar la fecha completa y el motivo sin depender de color o de pasar el cursor. |
| PX-09 y PX-11 · Pestañas y mapa | Probar primero una vista de resumen con enlaces directos. Mantener el historial, los enlaces actuales y las etapas futuras con el requisito que las habilita. Reducir pestañas si se siguen perdiendo usuarios después de esa prueba. La ayuda debe abrir el caso y la acción correspondientes. |
| PX-12 · Prueba de uso | Empezar antes del rediseño. La duración entre estados incluye esperas de terceros. Medir por separado el tiempo de trabajo en pantalla y los días de espera. |

**Cómo decidir qué mostrar.** Hoy `nucleo/pasos.py` toma la primera respuesta de los módulos. Probaría la
bandeja con tres grupos. «Puedo actuar» incluye tareas que la sesión puede completar. «Falta asignar» permite
tomar o repartir según el puesto. «En espera» explica de quién depende el avance y desde cuándo. Dentro de
cada grupo, ordenar por vencimiento y distinguir los casos sin fecha definida. Al completar una acción,
mostrar el resultado y el comprobante, con «Siguiente de mi lista» y «Volver a los resultados».

**Ejemplo de uso con un mismo folio**

| Momento | Qué leería la persona | Acción principal |
| --- | --- | --- |
| La Delegación recibe una solicitud incompleta | «Falta el plano. Se emitió el aviso. Puede completar hasta [fecha].» | «Adjuntar plano» junto a la observación. Mostrar el aviso y su entrega. |
| Se completan los documentos | «Documentación completa. Acuse disponible. Falta asignar la visita.» | «Programar visita». Ofrecer «Elegir técnico» y «Publicar en la cola» como alternativas. |
| La visita está publicada | «En cola desde [fecha]. Aún no hay técnico confirmado.» | «Ver estado». Al tomarla, el técnico ve la cita, la base declarada y «Abrir visita». |
| Se emite la constancia | «Visita verificada. La Delegación ya puede enviar el expediente.» | «Enviar a Dirección». Al confirmar, mostrar el acuse y «Volver a mis pendientes» con los filtros originales. |
| Dirección recibe el caso | «Validación sin asignar. Documentos y constancia disponibles.» | «Tomar y revisar». Si hay observaciones, mostrar «Emitir aviso» con el número de faltantes y la vista previa. |
| Vuelve un documento observado | «La Dirección pidió otra copia del plano porque no se lee el sello.» | «Sustituir archivo». Mostrar versión anterior y nueva, fecha de notificación y plazo. Al reenviar, Dirección ve primero lo que cambió. |

Es un ejemplo para programas con visita. En PEG se omite esa etapa. Para las acciones por lote, como el
Comité, se muestra el grupo y los folios que abarca. Para las devoluciones, el enlace abre directamente el
elemento observado. Quien ya entregó el trabajo ve el comprobante de envío y el destino permitido por su rol.

**Después de la aprobación.** En PS y RHF mostraría el saldo del vale tras cada entrega. En PSAHEM
separaría «Solicitud aceptada», «Remitida a la Fiduciaria», «Cheque emitido», «Enviado» y «Entregado»,
con fecha y responsable de cada movimiento. En la pantalla de pagos mostraría cada ministración con sus
soportes pendientes y el enlace al documento o tarea que falta. Así se distingue el envío de la solicitud
del pago registrado y se puede explicar una espera sin recorrer todas las pestañas.

**Prueba de uso propuesta.** Con datos ficticios, sin guion de clics y con los avisos inicialmente cerrados,
pedir a personal de ventanilla, Dirección y campo que complete el recorrido de la tabla. Añadir a una persona
beneficiaria que corrige un reporte devuelto y a un responsable que explica por qué un pago está pendiente.
Repetir en computadora y teléfono con otro folio equivalente. Registrar el primer clic, si termina sin ayuda,
los retrocesos, el tiempo activo y si identifica al siguiente responsable. Como meta inicial para el piloto,
al menos cuatro de cada cinco intentos por tarea deberían terminar sin ayuda y ninguno debería dejar al
usuario creyendo que envió, firmó o pagó algo que sigue pendiente. Son metas propuestas, pendientes de medición.

### 8.5 Ejecución de las pruebas y orden de trabajo recomendado

Corrí el servicio `pruebas` de Docker Compose con capturas desactivadas y resultados temporales. La batería
normal terminó con código 1. Pasaron **1,041 de 1,045** pruebas del sistema al primer intento.

| Grupo | Primer intento | Interpretación |
| --- | --- | --- |
| Sistema sin navegador | 975 de 977 en 558 s | Los procesos terminaron durante el barrido de textos P-33 y la medición de consultas de `test_nucleo_volumen.py`. No se informó una comparación fallida. |
| Sistema con Chromium | 66 de 68 en 501 s | En PS y PEG, al cambiar a Jurídica, la redirección al modelo de contrato interrumpió la navegación a la entrada. En la revisión anterior ocurrió en PS y CC. |
| Migraciones | Correctas | Coinciden con los modelos y se aplicaron desde cero. |
| Calculadora, por separado | 79 de 79 en 133 s al habilitar Chromium | En el entorno restringido pasaron 29 y 50 no pudieron abrir el navegador. Repetí el conjunto completo con el navegador disponible. |

**Repetición en serie.** Ejecuté las cuatro afectadas y añadí la guía CC como control, con
`pytest -p no:xdist --timeout=900 --durations=12`. Pasaron **5 de 5 en 554 s**. Volumen tomó 244 s, P-33
134 s y cada guía entre 46 y 57 s. En total, las **1,045 pruebas distintas del sistema pasaron al menos una vez**.
La ejecución paralela sigue sin ser estable. El límite ordinario de 300 s por prueba y la carga simultánea
son factores a medir. Los mensajes de los procesos caídos no permiten confirmar la causa.

Para comprobar la mejora, repetir con la configuración habitual de `docker/pruebas.sh` y conservar los tiempos
de cada grupo. En las guías CC, PS y PEG exigir que la versión nueva ya esté guardada antes de que Jurídica
abra el modelo. Verificar además que revisa esa misma versión.

**Orden propuesto para corregir y comprobar**

1. **Resultados y comprobantes.** Empezar con pruebas que reproduzcan RU-22 a RU-24 y RU-27 a RU-29.
   Confirmar con PROBOSQUE cómo resolver los incumplimientos de la lista y qué fecha rige el reporte PEG.
   Revisar si existen folios anteriores afectados antes de automatizar cualquier regularización.
2. **Continuidad y responsabilidades.** Resolver RU-01, RU-02, RU-25, RU-26 y RU-30 a RU-32 junto con las
   acciones visibles por permiso. Repetir cada recorrido de la tabla 8.1 desde la bandeja. Incluir el envío
   correcto y, como mínimo, una devolución que tenga que resolver otra persona.
3. **Facilidad de uso.** Medir el recorrido actual, probar el resumen de tarea y las confirmaciones con los
   mismos puestos, y comparar. Decidir después el alcance del registro por pasos y la agrupación de pestañas.

En cada entrega, guardar por separado el resultado inicial y las repeticiones, comprobar en pantalla qué quedó
registrado y verificar con la siguiente cuenta que se puede continuar. No dar por cerrado un hallazgo solo
porque la pantalla vuelve a abrir.
