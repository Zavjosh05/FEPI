# Tarea de auditoría · Mejoras de operación (Paso 31 del plan)

**Sistema de programas de PROBOSQUE · rama `mejoras-operacion` · preparada el 8 de diciembre de 2026 · bitácora `W-47`**

Esta tarea se ejecuta **cuando los Pasos 01 a 30 de [`PLAN_MEJORAS_OPERACION.md`](PLAN_MEJORAS_OPERACION.md) estén
hechos y commiteados**. Desarrolla el Paso 31: comprobar que los 28 puntos pedidos se cumplen, correr todas las
pruebas, preparar el **flujo de prueba nuevo de cada programa** (un solo caso por programa que recorra toda su
funcionalidad, con los caminos de error, como un archivo faltante) y, al terminar, **hacer el commit y subir la rama**.

Las decisiones que rigen la auditoría son las del plan (DEC-1 a DEC-9, bitácora `D-69` a `D-77`). Los insumos I-1 a I-7
no existen: lo que se audita en su lugar es el formato estándar o el supuesto de la sección 3.2 del plan.

---

## 1. Antes de empezar

1. Leer `AGENTS.md` y registrar la tarea en el tablero con los archivos que se van a tocar (sección 7 de este
   documento).
2. Confirmar en `AVANCE.md` que los Pasos 01 a 30 están en «Hecho» con su commit. Si alguno no lo está, **no se
   audita**: se deja un mensaje en el tablero con lo que falta.
3. `git status` limpio (o solo con trabajo propio) y `git pull` de `mejoras-operacion`.
4. Entorno limpio y con el código de la rama (en Windows, con `wsl` delante, desde `sistema/`):
   `docker compose down -v` y luego `docker compose up --build`. Abrir http://localhost:8080.
5. Mantener WSL vivo durante toda la auditoría (`wsl -e bash -lc "sleep 7200"` en segundo plano).
6. **Trabajar de día** (hora del centro de México): las pruebas de fechas fallan de noche (AGENTS.md, sección 4).
7. Reloj de la demostración: dentro del periodo de recepción de demostración (DEC-8: convocatorias 2026 abiertas hasta
   el 20-dic-2026). Para las etapas posteriores se avanza con `nucleo.reloj`, como en los recorridos actuales.

## 2. Cómo se registra un hallazgo

Cada hallazgo lleva un identificador `AU-nn` y va en el informe de auditoría (sección 6) con:

| Campo | Qué se escribe |
| --- | --- |
| Punto y paso | Punto de la petición (1 a 28) y paso del plan (01 a 30) |
| Severidad | **Bloqueante** (incumple una regla de las ROP, pierde datos, error 500, fuga de datos personales o de permisos), **Mayor** (el punto no se cumple completo), **Menor** (presentación, redacción) |
| Cómo se reproduce | Usuario, pantalla, datos y pasos |
| Qué se esperaba y qué pasó | Con captura en `documentacion/5_seguimiento/capturas_auditoria/` |
| Corrección | Commit que lo corrige y prueba nueva con el identificador de la historia |

Regla: **un hallazgo bloqueante o mayor se corrige antes de cerrar la auditoría**, con su prueba, su renglón `P-nn` en
la bitácora y su propio commit. Los menores se corrigen o quedan anotados como pendientes con el visto bueno de
Joshua. No se cambia código para que pase una prueba intermitente (AGENTS.md, sección 7).

## 3. Auditoría punto por punto

Para cada punto: correr la prueba automatizada indicada, comprobarlo a mano en la interfaz con el usuario indicado y
guardar una captura. Las pruebas son las que define el plan; si alguna no existe, es un hallazgo mayor.

| Punto | Qué se comprueba | Prueba automatizada | Comprobación manual (usuario) |
| --- | --- | --- | --- |
| 1 | Convocatorias vigentes resaltadas antes de iniciar sesión, con qué apoya, quién puede, quién no, qué entregar, qué respetar, dónde y cuándo; ROP y formatos como enlaces que responden; histórico visible pero secundario; dummy 2026 solo en estadísticas y marcado | `test_hu_8_1.py`, `test_hu_8_2.py`, `herramientas/verificar_enlaces_convocatorias.py` | Sin sesión, en escritorio y en teléfono |
| 2 | Seguimiento de años anteriores: procede y no procede en cada programa según la tabla del Paso 07 | `test_hu_1_1_refrendo_*` | `del_amecameca` con los antecedentes 2023-2025 |
| 3 | Varios grupos prioritarios; «Ninguno» excluyente; catálogo del formato (7 en A, 8 en B) | `test_hu_1_1_varios_grupos`, `…_ninguno_es_excluyente`, `…_grupos_del_formato_b` | Registro de CC y de MFS |
| 4 | Solo los documentos por subir; numeración y casillas de la sección IV de FO-PB-501-A y 501-B sin juntar; se activan y desactivan según el perfil; los generados por el sistema van aparte | `test_hu_1_1_documentos_formato_*`, `…_no_pide_lo_que_genera_el_sistema`, `…_casillas_separadas_del_formato` | Cambiar tipo de persona, concepto y representante legal y ver la lista |
| 5 | Número interior opcional; el FO-PB-502 imprime «S/N» | `test_hu_1_1_numero_interior_opcional`, `…_fo_pb_502_imprime_sn` | Registro sin número interior |
| 6 | Municipio de otra Delegación: leyenda con la Delegación que corresponde y bloqueo; polígono fuera de la jurisdicción | `test_hu_1_1_municipio_de_otra_delegacion_no_se_registra`, `…_poligono_fuera_de_la_delegacion` | `del_toluca` con un predio de Amecameca |
| 7 | Superficie bajo el mínimo del programa y del concepto: error inmediato y bloqueo | `test_hu_1_1_superficie_menor_al_minimo_*` | Los cinco programas con superficie |
| 8 | Ninguna ruta POST da error 500 con datos malformados; formatos de CURP, RFC, CP, teléfono, correo, fechas y decimales | `test_nucleo_robustez_formularios.py`; revisar `VALIDACIONES.md` | Registro con datos absurdos |
| 9 | Aviso flotante con la lista de errores; foco y marca en el primer campo con error; abre la pestaña que lo contiene | `test_nucleo_mensajes_flotantes.py`, recorrido del Paso 15 | Registro con varios errores |
| 10 | Visor de PDF, imagen y polígono, antes y después de enviar; 403 sin permiso | `e2e/test_recorrido_hu_1_1_visor.py` | Registro y expediente |
| 11 | Sugerencias desde la CURP sin sobrescribir; aviso si no coinciden las iniciales | `test_nucleo_curp.py` | Registro |
| 12 | Ningún `PRED-` en pantallas, PDF ni portal; búsqueda por folio de solicitud; folios anteriores en el formato | `test_hu_1_1_un_solo_folio_visible` | Expediente, acuses, contrato, portal |
| 13 | Técnico: solo sus visitas, mapa, puntos, coordenadas, fotos, constancia y polígono en GeoJSON, KML y SHP. Verificador: solo sus verificaciones, lista de lo acordado, fotos, acta | `test_hu_8_6.py`, `test_hu_8_7.py` | `tec_<delegación>` y `ver_<delegación>` en tamaño móvil |
| 14 | El polígono se sube en «Documentos»; «Ubicación» ya no pide archivos; shapefile obligatorio en MFS-ETF | `test_hu_1_1_poligono_en_documentos`, `test_hu_1_3_ubicacion_sin_carga_de_archivos` | Registro de MFS y de CC |
| 15 | Ningún paso duplicado de la matriz `MATRIZ_PASOS_Y_ACTORES.md` sigue en el sistema | Batería completa | Recorrer el trámite completo |
| 16 | Flujo registro → acuse con cita de visita → visita → constancia; no se envía a la Dirección sin constancia; PEG sin visita | `test_hu_1_3_flujo_registro_acuse_visita_constancia`, `test_hu_1_2_no_envia_sin_constancia` | `del_amecameca` y `tec_amecameca` |
| 17 | Ícono «Expediente» con todo lo adjuntado y generado por etapa; cada PDF generado con encabezado (qué es, folio, fecha); constancias nuevas; ZIP con índice | `test_hu_8_8.py` | Todos los roles y el portal |
| 18 | Asignación manual, automática equitativa y por cola; filtros (recientes, antiguos, etapa, programa, municipio, plazo, asignado a) | `test_hu_8_5.py` | `tit_amecameca` y dos operadores |
| 19 | CRUD de programas y convocatorias (borrar sin solicitudes, archivar con solicitudes, prellenar desde reglas, bloques libres) y de usuarios (desactivar, no borrar con historial); solo el administrador | `test_hu_8_3.py`, `test_hu_8_4.py` | `admin` y un usuario sin permiso |
| 20 | Solo se notifica lo negativo y lo positivo obligatorio por las ROP | `test_nucleo_notificaciones.py` | Recorrido completo revisando notificaciones y correos |
| 21 | Lista del dictamen técnico según el perfil; cumple / no cumple / no aplica; «No aplica» con razón | `test_hu_2_1_lista_segun_perfil_*` | `dir_drff` con dos perfiles distintos del mismo programa |
| 22 y 26 | Tres tipos de criterio (DEC-5): con puntaje y marcador, preferencia con cumple / no cumple / no aplica, informativo fuera de la captura | `test_hu_2_1_criterio_con_puntaje_tiene_marcador`, `…_informativo_no_se_captura` | PSAHEM o PEG (puntaje) y CC (preferencia) |
| 23 | Comentario solo y obligatorio al no aprobar | `test_hu_1_2_sin_comentario_al_aprobar`, `test_hu_1_4_comentario_obligatorio_al_rechazar` | Revisión de requisitos y de reportes |
| 24 | Una etapa cerrada no se edita sin autorización del titular; la autorización abre solo esa etapa; trazabilidad | `test_hu_8_9.py` | Operador y `tit_<unidad>` |
| 25 | Fundamentación de la factibilidad en pantalla, PDF y listado | `test_hu_2_1_pdf_trae_fundamentacion` | `dir_drff` |
| 27 | Cola que asigna cada expediente a una sesión: puntuación desglosada, capacidad, reparto parejo, aviso al no caber antes del límite, nunca invierte la prioridad de las ROP dentro del programa | `test_hu_8_10.py` | `comite` con dos sesiones y diez expedientes |
| 28 | Reportes periódicos en el portal con el folio: capturar, corregir uno devuelto; monitoreo con semáforo; un mes sin reporte da señalamiento y tres seguidos, propuesta de cancelación | `test_hu_8_11.py`, `test_hu_4_1.py`, `test_hu_4_3.py` | Persona en el portal, Delegación y `dir_dpf` |

## 4. Revisiones que cruzan todo el sistema

1. **Reglas de Operación.** Todo requisito, plazo, monto y superficie que muestre o valide el sistema sale de
   `sistema/reglas/*.json` con su numeral. Muestreo: tres datos por programa contra el texto
   `ROP_PROBOSQUE_2026_texto.txt` (con su línea). Lo que sea supuesto está marcado como tal en la interfaz o en los datos.
2. **Permisos.** Por cada rol (operador, titular, técnico, verificador, Dirección, Unidad Jurídica, Secretaría del
   Comité, Administración y Finanzas, vivero, fiduciaria, administrador, persona beneficiaria): ve solo lo suyo y recibe
   403 en lo ajeno, incluidas las URL de archivos.
3. **Datos personales.** Ninguna CURP, nombre ni correo en URL, registros de Nginx o Django, mensajes de commit ni
   enlaces públicos. Los listados públicos solo muestran lo que permiten las ROP.
4. **Trazabilidad.** Toda alta, cambio, asignación, autorización y reprogramación deja usuario, fecha, hora y valores
   anteriores y nuevos.
5. **Hora local.** Todo lo que se muestra va en hora del centro de México (`test_nucleo_hora_local.py`).
6. **Documentos generados.** Todos con el encabezado estándar del Paso 21 y sin cortes del resultado o del sello entre
   hojas (`pruebas/paginas_pdf.py`, como P-45).
7. **Accesibilidad básica** en las páginas públicas y en las vistas de técnico y verificador: contraste, teclado,
   etiquetas y tamaño móvil.
8. **Migraciones.** `makemigrations --check` limpio; aplicar sobre un respaldo de la base de `integracion-procesos-3fn`
   con datos de demostración, comprobar conteos antes y después y revertir (como en `D-62`).
9. **Volumen.** `test_nucleo_volumen.py` en verde con las tablas nuevas.
10. **Almacenamiento.** Las fotos se comprimen; no se versionan fotos, rásters ni MP4 grandes.

## 5. Batería de pruebas

Desde `sistema/`, dentro de WSL:

| Qué | Comando | Resultado esperado |
| --- | --- | --- |
| Batería completa (rápidas, navegador y migraciones) | `docker compose --profile pruebas run --rm pruebas` | Todo en verde |
| Con los PDF reales | `docker compose --profile pruebas run --rm -e PDF_REAL=1 pruebas` | Todo en verde |
| Migraciones | `docker compose --profile pruebas run --rm pruebas python manage.py makemigrations --check --dry-run` | Sin cambios |
| Volumen | `docker compose --profile pruebas run --rm pruebas pytest pruebas/test_nucleo_volumen.py -q` | En verde |
| Calculadora (desde la raíz) | `.venv/Scripts/python.exe -m pytest calculadora/pruebas -q` | En verde |
| Flujos por programa (sección 6) | `docker compose --profile pruebas run --rm pruebas pytest -p no:xdist pruebas/e2e/test_flujo_completo_<programa>.py -q` | Seis en verde |

Si una prueba falla: repetirla sola. Si es de las intermitentes conocidas (fechas de noche, P-44,
`test_hu_7_4_el_modo_un_anio_no_muestra_la_tarjeta`) y pasa sola, se anota y no se toca el código. Si falla otra vez,
es un hallazgo.

## 6. Flujo de prueba nuevo por programa

Al final de la auditoría, con todo en verde, se rehace `datos_prueba_programas/` para que cada programa tenga **un solo
caso que recorra toda su funcionalidad**, incluidos los errores. Se parte de los casos actuales (mismo predio,
municipio y Delegación, para no perder lo que ya se probó) y se les agregan los pasos nuevos.

### 6.1 Qué se entrega por programa

| Archivo o carpeta | Contenido |
| --- | --- |
| `GUIA_DE_LLENADO_<CLAVE>.pdf` | El caso completo, paso por paso, con el usuario, la pantalla, el dato que se captura, el archivo que se sube y **lo que debe pasar**, incluidos los errores esperados |
| `00_convocatoria/` | Captura de referencia de la ficha pública del programa |
| `01_registro/` | Documentos numerados como las casillas de la sección IV del formato del programa (FO-PB-501-A, 501-B o la solicitud del PEG), con el número e inciso del formato en el nombre (`04_casilla_4_propiedad.pdf`, `10b_casilla_10b_carta_abastecimiento.pdf`) |
| `01_registro/faltante/` | Lo que se entrega después del aviso de faltantes |
| `02_visita_tecnica/` | Puntos del técnico (tabla de coordenadas), fotos de evidencia de prueba y la constancia esperada (no en PEG) |
| `NN_<etapa>/` | Archivos de las etapas siguientes, en el orden del trámite |
| `pruebas_negativas/` | Todo lo que el sistema debe rechazar (sección 6.3) |
| `antecedentes/` | Datos del caso de seguimiento de años anteriores que procede y del que no procede |
| `datos_captura.json` | Los valores del registro en el orden de la pantalla, incluida la variante con errores |
| `pruebas/e2e/test_flujo_completo_<clave>.py` (en `sistema/`) | El mismo caso automatizado con Playwright |

Se generan con `herramientas/generar_datos_prueba_programas.py` (ampliado) y la guía se comprueba registrando el caso
con `herramientas/revisar_formulario_registro.py` (`MODO=extraer` y luego `MODO=validar`). Todos los datos son ficticios.
El README de `datos_prueba_programas/` se actualiza con las carpetas nuevas y los usuarios nuevos.

### 6.2 Esqueleto común (los 15 tramos del Paso 31)

Cada caso recorre estos tramos en este orden; la sección 6.4 dice qué cambia en cada programa.

| # | Tramo | Qué debe pasar |
| --- | --- | --- |
| 1 | Ficha pública de la convocatoria y del histórico, sin sesión | Convocatoria resaltada, documentos enlazados, estadísticas marcadas como muestra en 2026 |
| 2 | Registro en una Delegación que no corresponde | Leyenda con la Delegación correcta y bloqueo |
| 3 | Registro con superficie bajo el mínimo | Error y foco en el campo |
| 4 | Registro con un archivo de formato equivocado y un polígono inválido | Rechazo junto al campo; los demás datos y archivos se conservan |
| 5 | CURP con dígito verificador erróneo; luego la correcta | Error; con la correcta, sugerencias de fecha, sexo y entidad sin sobrescribir |
| 6 | Varios grupos prioritarios y sin número interior | Se aceptan; el FO-PB-502 imprime «S/N» y marca cada grupo |
| 7 | Registro **con un archivo obligatorio faltante** | Aviso de faltantes con plazo de 5 días hábiles, sin acuse |
| 8 | Entrega del faltante | Acuse con cita de visita (fecha, lugar, técnico) y un solo folio |
| 9 | Visita técnica desde la vista del técnico | Puntos, coordenadas, fotos, constancia y polígono vigente |
| 10 | Validación de la Dirección con un documento rechazado | Comentario obligatorio; sin comentario en los aprobados; la persona recibe la notificación del rechazo |
| 11 | Corrección de un paso anterior | Sin autorización no se puede; el titular rechaza una vez y autoriza la segunda |
| 12 | Dictamen técnico y jurídico | Lista según el perfil, criterios en sus tres tipos, fundamentación en el PDF |
| 13 | Programación en sesiones del Comité y sesión de aprobación | Puntuación desglosada, sesión asignada, acta |
| 14 | Contrato, pagos, verificación de cumplimiento y reportes o informes | Según el programa; solo se notifican los rechazos y lo obligatorio |
| 15 | Expediente completo, cierre y estadísticas; seguimiento de años anteriores (procede y no procede) | ZIP con índice; estadísticas reales reemplazan el dummy; antecedentes |

### 6.3 Pruebas negativas por programa

Se conservan las actuales (`archivo_extension_no_permitida.txt`, polígono fuera del municipio, con autocruce, con
cambio de lugar y con diferencias del técnico) y se agregan:

| Archivo o dato | Qué debe pasar |
| --- | --- |
| `superficie_bajo_minimo` (valor en `datos_captura.json`) | Error con el mínimo y su numeral |
| `curp_digito_erroneo` (valor) | Error de CURP |
| `poligono_otra_delegacion.geojson` | Bloqueo por jurisdicción |
| `documento_vacio.pdf` (0 bytes) y `pdf_falso.pdf` (texto con extensión PDF) | Rechazo del archivo |
| `foto_sin_coordenadas.jpg` | El técnico la puede subir, pero la constancia marca «sin coordenadas» |
| `texto_largo.txt` (10 000 caracteres para un campo de texto) | Error de longitud, nunca 500 |

### 6.4 El caso de cada programa

Los datos base son los del caso actual de cada carpeta. Usuarios nuevos del Paso 01: técnico `tec_<delegación>`,
verificador `ver_<delegación>` y titular `tit_<delegación>` de la Delegación del caso (crearlos para Valle de Bravo si
no existen).

#### CC · Capturando Carbono (`del_amecameca`)

| Dato | Valor |
| --- | --- |
| Predio | Paraje Los Pinos de Nexapa, San Pedro Nexapa, Amecameca |
| Persona | Física; formato FO-PB-501-A + FO-PB-502 |
| Modalidad | Reforestación (de cuatro o más años), 10 ha: régimen de dos ministraciones, 70 % y 30 % (más de 5 ha) |
| Grupos | Dos del catálogo de 7 del FO-PB-501-A |

Tramos propios:

- **Tramo 2:** `del_toluca` intenta registrarlo.
- **Tramo 3:** 0.8 ha (mínimo 1 ha, ROP CC 8.1.1.1).
- **Tramo 7:** falta la casilla 4 (propiedad o posesión).
- **Tramo 12:** las preferencias de CC (reforestación y refrendo) se marcan cumple / no cumple / no aplica.
- **Tramo 14:**
  - FO-PB-520-B en formato estándar.
  - Primera ministración.
  - Verificación de cumplimiento por `ver_amecameca` con fotos.
  - Informe Final FO-PB-509-A en formato estándar, enviado por el portal; un primer envío devuelto con comentario y
    corregido.
  - Segunda ministración.
- **Tramo 15:**
  - Procede: refrendo de una beneficiaria de 2025 que concluyó, con documentación legal de 2024.
  - No procede: beneficiaria de 2025 con incumplimiento, o con documentación de 2022 (más de 3 años).

#### MFS · Manejo Forestal Sustentable (`del_amecameca`)

| Dato | Valor |
| --- | --- |
| Predio | Ejido Bosque Los Volcanes, San Antonio Zoyatzingo, Amecameca |
| Persona | Núcleo agrario; formato FO-PB-501-B + FO-PB-502 |
| Modalidad | ETF 3, Programa de Manejo Forestal Maderable de más de 95 a 250 ha, 120 ha, con prestador con RFN |
| Grupos | Dos del catálogo de 8 del FO-PB-501-B, incluidas «mujeres cuidadoras» y «mujeres privadas de su libertad» como casillas separadas |

Tramos propios:

- **Tramo 3:** 90 ha (fuera del rango de ETF 3), que debe dar error aunque supere el mínimo general.
- **Tramo 7:** falta el **shapefile** (casilla 8, obligatoria en ETF).
- **Tramo 14:**
  - Bitácora o entregable del ETF (8.1.7 m), revisado con un primer envío devuelto.
  - Ministraciones de 70 % y 30 %.
- **Tramo 15 (no procede):** MFS no tiene refrendo; un núcleo que ya recibió ETF 3 en 2025 queda inelegible para el
  mismo concepto (8.1.1.3 c), con el numeral en el mensaje.
- **Caso adicional de seguimiento (procede):** un mantenimiento de certificación FSC (concepto 13) con certificado
  previo.

#### PS · Plantaciones Sustentables (`del_amecameca`)

| Dato | Valor |
| --- | --- |
| Predio | Rancho Plantación Los Pinos, San Rafael, Tlalmanalco |
| Persona | Física; formato FO-PB-501-A + FO-PB-502 |
| Modalidad | Concepto I, plantación forestal comercial maderable y no maderable, 4 ha |

Tramos propios:

- **Tramo 3:** 0.7 ha, que debe dar error porque el Concepto I pide 1 ha aunque el programa admite 0.5 ha en
  mantenimiento.
- **Tramo 4:** variante con 1 ha y el archivo `poligono_1ha_tres_partes.geojson`; para 1 ha el máximo es de dos
  polígonos (7.2, criterio general 2).
- **Tramo 7:** falta la identificación oficial (casilla 1).
- **Tramo 14:**
  - Vale de planta y salida en `vivero`.
  - Verificación con 3.6 de 4 ha (90 %) y ajuste proporcional (ajuste mínimo de 70 %, 7.2, criterio general 10).
- **Tramo 15:**
  - Procede: Concepto II, mantenimiento de una plantación apoyada en 2024.
  - No procede: plantación de 2022, que rebasa tres años.

#### RHF · Restauración Hidrológico-Forestal (`del_amecameca`)

| Dato | Valor |
| --- | --- |
| Predio | Microcuenca Barranca Honda, Santiago Cuauhtenco, Amecameca |
| Persona | Núcleo agrario; formato FO-PB-501-A + FO-PB-502 |
| Modalidad | Restauración Forestal Integral, Modalidad dos, 8 ha, con PTRFI (casilla 9) |

Tramos propios:

- **Tramo 3:** 0.4 ha (mínimo 0.5 ha).
- **Tramo 4:** un polígono con una parte de 0.2 ha (cada polígono, al menos 0.25 ha, 8.1.1.1 c).
- **Tramo 7:** falta el acta de incorporación (casilla 5), sin juntarla con la de elección (casilla 6).
- **Tramo 9:** el técnico registra una cobertura arbórea mayor a 49 % en una parte, y el dictamen lo marca
  (8.1.1.1 a).
- **Tramo 14:** vale de planta y verificación con la regla de ajuste mínimo de 70 %.
- **Tramo 15:**
  - Procede: preservación de reforestaciones establecidas en 2024, con superficie y PTRFI sin cambios (refrendo
    simplificado).
  - No procede: superficie distinta a la del PTRFI anterior.

#### PSA · PSAHEM (`del_valle`)

| Dato | Valor |
| --- | --- |
| Predio | Bosque Hidrológico Monte Alto, Avándaro, Valle de Bravo |
| Persona | Núcleo agrario; formato FO-PB-501-A + FO-PB-502 |
| Modalidad | Cuenca Alta, 50 ha |

Tramos propios:

- **Tramo 3:** 15 ha (mínimo 20 ha).
- **Tramos 3 y 4:**
  - 420 ha sin certificado FSC: error, el máximo es 400.
  - 420 ha con certificado de manejo forestal (casilla 11): se acepta, el máximo con FSC es 450.
- **Tramo 7:** falta el acta de elección del órgano de representación (casilla 6).
- **Tramo 12:** criterios con puntaje y su marcador del valor esperado.
- **Tramo 13:** la cola respeta el orden por puntaje.
- **Tramo 14:**
  - Revisión satelital.
  - Pago por cheque: `comite` remite, `fiduciaria` emite, la Delegación entrega.
  - Informe final con comprobación de gastos (8.1.7 fr. XVII).
- **Tramo 15:**
  - Procede: refrendo con el mismo polígono de 2025.
  - No procede: polígono distinto.
  - Caso adicional: fondos concurrentes CONAFOR con año de convenio.

#### PEG · Programa Estatal de Guardabosques (`del_amecameca`)

| Dato | Valor |
| --- | --- |
| Predio | Ejido San Juan Grande, San Juan Grande, Amecameca |
| Persona | Núcleo agrario con su Guardabosque; Solicitud Única del PEG, sin FO-PB-502 ni polígono |

Tramos que cambian:

- **Tramos 3, 4 y 9:** no aplican (sin superficie, sin polígono, sin visita); la guía lo dice expresamente.
- **Tramo 7:** falta la credencial o el acta del órgano de representación.
- **Variante negativa:** el órgano de representación está vencido a la fecha de recepción (8.1.1.2), lo que bloquea el
  registro.
- **Tramo 12:** criterios con puntaje.
- **Tramo 13:** sesión del CASPEG.
- **Tramo 14:**
  - Reportes mensuales por el portal desde el mes de la firma, en el formato estándar y con el calendario supuesto
    (quinto día hábil del mes siguiente).
  - Un reporte devuelto con comentario y corregido.
  - Un mes sin reporte, que da señalamiento de suspensión temporal (8.1.9.1).
  - Tres meses seguidos sin reporte en una segunda persona, que da propuesta de cancelación.
  - Evaluación de `dir_dpf` y validación del CASPEG.
- **Tramo 15:**
  - Procede: ratificación con escrito del órgano vigente (8.1.2 k).
  - No procede: el órgano cambió (8.2).

## 7. Documentación, commit y subida

1. **Informe** `documentacion/5_seguimiento/AUDITORIA_MEJORAS_OPERACION.md` y su PDF (`herramientas/md_a_pdf.py`) con:
   - La tabla de la sección 3, con resultado, prueba y captura de cada punto.
   - Las revisiones de la sección 4.
   - Los hallazgos `AU-nn` y su corrección.
   - El resultado de la batería (número de pruebas rápidas y de navegador, fecha y hora).
   - El estado de los seis flujos por programa.
2. **Actualizar**:
   - `sistema/README.md` (usuarios y rutas nuevas).
   - `MANUAL_DE_USUARIO.md` y `GUIA_DE_INICIO.md`.
   - `modelo_datos.md`, el diseño de persistencia y el modelo relacional.
   - La propuesta y `CAMBIOS_HU.md`.
   - `PREGUNTAS_PENDIENTES_PROBOSQUE.md` (parte D).
   - `datos_prueba_programas/README.md`.
   - La bitácora (renglón de la auditoría y uno `P-nn` por hallazgo corregido), `AVANCE.md` y el tablero.
3. **Commit** solo de los archivos propios (`git add` con rutas), en español, que diga qué y por qué, sin líneas de
   coautoría; los hallazgos corregidos van en sus propios commits, antes del de la auditoría.
4. **Subir la rama:** `git push origin mejoras-operacion`, sin `--force`. No se fusiona en `main` ni en `prototipos`.
5. **Tablero:** renglón en «Terminado» con el commit y el resultado de la batería, y un mensaje para Joshua con lo
   que queda por decidir (fusión, preguntas al cliente).

**La auditoría está terminada cuando:**

- Los 28 puntos están en «Cumple» o tienen un pendiente aceptado por Joshua.
- No queda ningún hallazgo bloqueante ni mayor abierto.
- La batería completa y los seis flujos están en verde.
- La documentación está al día.
- La rama está subida.
