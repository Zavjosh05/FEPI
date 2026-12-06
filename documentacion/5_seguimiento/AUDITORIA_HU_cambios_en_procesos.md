# Auditoría de cumplimiento de historias de usuario y formatos

**Sistema de programas de PROBOSQUE · rama `cambios-en-procesos` · décima revisión y revisión por módulo**

| Dato | Valor |
| --- | --- |
| Fecha | 4 de diciembre de 2026 (revisiones 1 a 6) y 5 de diciembre de 2026 (decisiones, plan y revisiones séptima a décima) |
| Primera revisión | Commit `07584c0` («Cambios en procesos: registro con documentos, formularios dinámicos, firma electrónica y validación de polígonos») |
| Segunda revisión | Commits de corrección `e2101b0`, `8dcc3e3`, `ba6d055`, `6271f86` y `1c2ff5d` |
| Tercera revisión | Commits de corrección `a2faf75`, `ce5ba89` y `115fd32` |
| Cuarta revisión | Commit `7f4d729` (T-01 y T-03) y revisión del proyecto completo |
| Quinta revisión | Commits `cfa8dc5` (R-1 y R-6) y `61305f0` (manual, guía, datos de prueba y repositorio) |
| Sexta revisión | Commits `7903d35` (V-01 a V-03) y `42688a5` (capturas del manual, AC y pares de prueba, D-51); punta de la rama: `42688a5` |
| Séptima revisión | Rama `integracion-procesos-3fn` desde `main` (`52628d7`): commits `5cd1492`, `f07af78`, `573808a`, `e17e5da` y `5a692ef` |
| Octava revisión | Commit `27abf1c` (X-01 a X-04, 0-n y 0-o; D-62); `27abf1c` |
| Novena revisión | Commit `acceab0` (Y-01 y Y-02, D-63) |
| Últimas correcciones | Preparadas sobre `32e18ed` (G-10: guía del flujo completo por programa) |
| Décima revisión | Commit `d87ae6a` (C-1, C-2 y C-3; D-64, P-43 y R-21); punta de la rama: `d87ae6a` |
| Base | `cambios-en-procesos` nació de `main` en `b143729`; la integración parte de `main` en `52628d7` (base 3FN) |
| Referencias | Historias y criterios de `sistema/especificacion/modelo.json`; texto de las ROP 2026 con los anexos FO-PB-501-A (v15), FO-PB-501-B (v6) y FO-PB-502 (v14); `sistema/reglas/<CLAVE>.json`; `documentacion/5_seguimiento/BITACORA.md` |
| Alcance | Módulos M1 a M6 (HU-1.1 a HU-6.3) en CC, MFS, PS, RHF, PSAHEM y PEG. La Calculadora (HU-7.x) queda fuera |

> **Cómo leer este documento.**
>
> - **«Revisión por módulo» va primero: revisa otra vez cada historia de M1 a M6 contra el código y las pruebas, con
>   HU-1.1 y HU-1.2 como un solo paso.**
> - **«Décima revisión» va después: revisa el cierre de C-1 a C-3 y dice qué queda (C-4, C-5 y Z-03).**
> - **«Últimas correcciones» va después: es la lista de trabajo para cerrar la auditoría, con el cambio exacto, la
>   prueba y cuándo se da por hecho cada punto.**
> - **«Novena revisión» va después: revisa el cierre de Y-01 a Y-03 y trae la observación Z-01.**
> - **«Octava revisión» va después: revisa el cierre de X-01 a X-04 y trae las observaciones Y-01 a Y-03.**
> - **«Séptima revisión» va después: compara el plan con lo hecho en la rama de integración, trae los hallazgos X-01 a
>   X-04 y las pruebas.**
> - **«Lo que falta para cerrar la auditoría» está justo después.**
> - **«Decisiones del 5 de diciembre de 2026», «Verificación de la base de datos» y «Plan de trabajo» van primero:
>   dicen qué se decidió, que la rama no está sobre la base 3FN y en qué orden hacer todo.**
> - **«Plan de la base de datos y de ejecución de los cambios» dice cómo llevar los cambios a la base 3FN sin romper la
>   aplicación: migraciones aditivas, respaldo, pruebas en base vacía y con datos, reversibilidad y vuelta atrás.**
> - **«Requisitos de la rama» compara cada nota de revisión que dio origen a esta rama con el estado actual.**
> - **«Lo que falta para cerrar la auditoría» dice qué queda pendiente.**
> - **«Enfoque: lo que se debe hacer ahora» ordena por pasos todo el trabajo que falta en el proyecto**, incluida
>   la documentación que la auditoría no cubría.
> - **«Propuesta de cambios en los procesos» plantea, sin código, la visita de campo con técnico asignado, la
>   revisión satelital preliminar y los procesos que verifican técnicos o terceros.**
> - La sección 1 resume la tercera revisión.
> - **La sección 2, «Sección a corregir», junta en un solo lugar todo lo que sigue pendiente**: es la lista de
>   trabajo para las siguientes correcciones y auditorías.
> - La sección 3 da el estado de los hallazgos de la primera revisión; la 4, el de los de la segunda (N-01 a N-07);
>   la 5 trae los hallazgos nuevos de esta revisión.
> - La sección 6 da el veredicto por historia; la 7, las pruebas; y la 8, los límites.
> - Los anexos conservan el detalle de las revisiones anteriores.

---

## Revisión por módulo: cada historia contra el código y las pruebas (5-dic-2026)

Revisión pedida después de la décima, sobre `d87ae6a`: cada historia de M1 a M6 (HU-1.1 a HU-6.3; la Calculadora,
HU-7.x, queda fuera) contra sus criterios de `modelo.json`, el código y sus pruebas. **HU-1.1 y HU-1.2 se revisan
como un solo paso**, porque desde esta rama los documentos se suben al registrar y el acuse solo sale con todo
completo.

**Cómo se revisó.** De cada historia se sacaron sus criterios de `modelo.json` y sus pruebas (las que llevan su
identificador, `test_hu_x_y_…`, incluidas las de `test_cambios_procesos.py` y los recorridos de navegador), y se
comprobó que cada criterio tenga código y al menos una prueba, también el de trazabilidad (regla 8). Las pruebas son las
de la décima revisión: 720 de 721 rápidas (la otra pasa sola, Z-03) y 42 de 42 de navegador.

### M1 · Recepción (HU-1.1 a HU-1.4)

| HU | Criterio | Dónde se cumple | Pruebas | Veredicto |
| --- | --- | --- | --- | --- |
| HU-1.1 + HU-1.2 | Folio único | `registrar_solicitud` (`recepcion/servicios.py`) | `test_hu_1_1_genera_folio_unico` | Cumple |
| | Acuse solo con todo completo; si falta algo, aviso por correo con fecha límite (R-1) | Registro con `exigir_documentos=True` (`recepcion/views.py`); aviso en `transaction.on_commit(…, robust=True)`; acuse al completar en «Requisitos» (`revisar_requisito`) | `…criterio_r1_acuse_solo_completo…`, `…registro_con_faltantes_genera_aviso…`, `…aviso_faltantes_no_envia_correo_si_falla_la_transaccion`, `…on_commit_robusto…` | Cumple |
| | Cada requisito entregado (con archivo), faltante o no aplica | En el mismo formulario del registro; los condicionales y los faltantes se revisan después en «Requisitos» | `test_hu_1_2_cada_requisito_queda_entregado_o_faltante`, `…entregado_requiere_archivo…`, `…obligatorio_no_puede_marcarse_no_aplica`, `…m06_actas_nucleo…` | Cumple |
| | Expediente en la Dirección con fecha y hora | «Enviar expediente digital a la Dirección», bloqueado con faltantes | `test_hu_1_2_expediente_digital_en_la_direccion…`, `…no_se_envia_con_faltantes…`, recorrido `revision_y_envio` | Cumple |
| | Trazabilidad | `@registra_usuario` e historial | `test_hu_1_1_trazabilidad`, `test_hu_1_2_trazabilidad` | Cumple |
| HU-1.3 | Polígono asociado; anterior y nuevo si cambia de lugar | `registrar_poligono` con historial de polígonos | `…existe_poligono…`, `…cambia_de_lugar…`, `…correccion_en_el_mismo_lugar…` | Cumple |
| | Técnico del catálogo y resultado de la visita | `asignar_tecnico`, `registrar_resultado_visita` (Cambio 1) | `…visita_campo_terreno_asignacion_reasignacion_diferencias_y_dictamen`; comprobado otra vez con los archivos de G-10 | Cumple |
| | Trazabilidad | Historial de `VisitaCampo` y del polígono | `test_hu_1_3_trazabilidad` | Cumple |
| HU-1.4 | Validado o con aviso de faltantes con fecha límite y observación por faltante | Pantalla de validación de la Dirección | 16 pruebas, recorrido incluido | Cumple |
| | Refrendo: documentación de hasta 3 años válida | Revisión con las reglas | Pruebas de refrendo de `test_hu_1_4` | Cumple |
| | Trazabilidad | | `test_hu_1_4_trazabilidad` | Cumple |

### M2 · Dictamen y Comité (HU-2.1 a HU-2.4)

| HU | Criterio | Dónde se cumple | Pruebas | Veredicto |
| --- | --- | --- | --- | --- |
| HU-2.1 | Dictamen factible o no factible con motivo, en PDF con folio | `dictaminar` (`dictamen/tecnico.py`); exige visita verificada (Cambio 1) | `…cada_solicitud_tiene_dictamen…`, `…se_expide_como_documento_adjunto`, `…dictamen_tecnico_bloquea_fuera_rango…` | Cumple |
| | Listado preliminar | «Listados → Listado preliminar» | `…existe_listado_preliminar…` | Cumple |
| | PEG en 45 días hábiles | Plazo del dictamen | `…peg_dictamen_dentro_de_45_dias…`, `…fuera_de_plazo…`, `…por_vencer…` | Cumple |
| | Trazabilidad | `@registra_usuario` en `dictaminar` e historial en `DictamenTecnico` | **No hay prueba** que lo compruebe | **Cumple en el código, sin prueba (Z-04)** |
| HU-2.2 | Dictamen procedente o no, en PDF; propiedad; cotejo con Incumplidas y predios sancionados | `dictamen/juridico.py`; cotejo a todas las personas (N-05) | 18 pruebas, recorrido incluido | Cumple |
| | Trazabilidad | | `test_hu_2_2_trazabilidad` | Cumple |
| HU-2.3 | Convocatoria, acta con listados y autorización, vistas de candidatos y beneficiarios | Sesiones del Comité; quórum sin premarcar | 17 pruebas, recorrido incluido | Cumple |
| | Trazabilidad | | `test_hu_2_3_trazabilidad` | Cumple |
| HU-2.4 | Acuerdo por incidente con causa, expedientes y área; reasignación en orden sin rebasar lo liberado | Sesiones de seguimiento | 21 pruebas, recorrido incluido | Cumple |
| | Trazabilidad | | `test_hu_2_4_trazabilidad` | Cumple |

### M3 · Publicación y contrato (HU-3.1 a HU-3.4)

| HU | Criterio | Pruebas | Veredicto |
| --- | --- | --- | --- |
| HU-3.1 | Listados publicados; aviso con acuse, envío y notificación; trazabilidad | 26 (con `…trazabilidad_de_la_publicacion…`) | Cumple. Las ROP no dan fecha de publicación (B-6 de las preguntas): se registra la real |
| HU-3.2 | Contrato sobre modelo validado; envío con fecha y hora; trazabilidad | 24 (con `…trazabilidad_del_modelo_y_del_contrato`) | Cumple |
| HU-3.3 | Firma en plazo; MFS con contrato de servicios técnicos y carta, PEG con credencial; sin firma se señala; trazabilidad | 38 (con `…trazabilidad_de_la_firma…`); W-01 y W-02 corregidos | Cumple |
| HU-3.4 | Vale vigente por especie y cantidad; salida con especie, cantidad y fecha; vencido no vale y se repone; trazabilidad | 28 (con `…trazabilidad_del_vale…`); B-07 aplicado | Cumple. En PS no hay reposición porque las ROP no la prevén (B-8 de las preguntas) |

### M4 · Ejecución (HU-4.1 a HU-4.3)

| HU | Criterio | Pruebas | Veredicto |
| --- | --- | --- | --- |
| HU-4.1 | Envío con acuse; en ventanilla, el mismo registro; trazabilidad | 19 (2 recorridos y `…trazabilidad_de_los_envios…`) | Cumple |
| HU-4.2 | Verificación con superficie y ajuste en plazo; incidencias con documento; trazabilidad | 20 (con `…trazabilidad_de_la_verificacion…` y la de la revisión satelital) | Cumple. La revisión satelital nunca cambia el estado (Cambio 2) |
| HU-4.3 | Evaluación por Guardabosque y periodo; quién no entregó; trazabilidad | 16 (con `…trazabilidad_de_la_revision…`) | Cumple |

### M5 · Pagos (HU-5.1 a HU-5.3)

| HU | Criterio | Pruebas | Veredicto |
| --- | --- | --- | --- |
| HU-5.1 | Solicitud con todos sus soportes; envío con fecha y hora; trazabilidad | 25 (con `…trazabilidad_del_oficio…`) | Cumple |
| HU-5.2 | Pago ligado a su solicitud con fecha; PSAHEM con remisión a la Fiduciaria; trazabilidad | 28 (con `…trazabilidad_de_la_revision_y_del_pago`) | Cumple. Quién remite a la Fiduciaria: B-10 de las preguntas |
| HU-5.3 | Cheque por persona y ministración con envío; fecha de entrega; trazabilidad | 18 (con `…trazabilidad_del_cheque`) | Cumple |

### M6 · Seguimiento y cierre (HU-6.1 a HU-6.3)

| HU | Criterio | Pruebas | Veredicto |
| --- | --- | --- | --- |
| HU-6.1 | Propuesta con recurso liberado en el orden de la lista; solicitudes con acuse; trazabilidad | 21 (con `…trazabilidad_de_la_solicitud…`) | Cumple |
| HU-6.2 | Omisión con plazo; cancelación con requerimiento, monto y cuenta; inscripción en Incumplidas; trazabilidad | 16 (con `…trazabilidad_del_aviso…`) | Cumple |
| HU-6.3 | Resultados finales cuadran; padrón publicado y actualizado; informe con fecha y hora; trazabilidad | 16 (con `…trazabilidad_del_cierre…`) | Cumple |

### Hallazgos de la revisión por módulo

| ID | Prioridad | Qué pasa | Dónde | Qué hacer |
| --- | --- | --- | --- | --- |
| Z-04 | Baja | HU-2.1 no tiene prueba de su criterio de trazabilidad. El código sí guarda el historial (`@registra_usuario` en `dictaminar` e `HistoricalRecords` en `DictamenTecnico`), pero ninguna prueba lo comprueba, y la regla 8 pide una por criterio. Viene de `main` | `sistema/pruebas/test_hu_2_1.py` | Agregar `test_hu_2_1_trazabilidad`: dictaminar, cambiar el dictamen y comprobar en el historial el usuario, la fecha y hora y los valores anterior y nuevo, como `test_hu_2_2_trazabilidad` |
| Z-05 | Baja (decide Joshua) | La unión de HU-1.1 y HU-1.2 está en el sistema y en `CAMBIOS_HU.md`, pero no en el texto de las historias. HU-1.1 dice «registrar la solicitud con los datos generales…, del predio y del programa», sin los documentos, y HU-1.2 sigue como un paso aparte de revisión. Además, la nota del 4-dic de `CAMBIOS_HU.md` todavía dice que con faltantes «no genera folio ni acuse», lo que ya cambió con R-1 | `sistema/especificacion/modelo.json`, `CAMBIOS_HU.md`, propuesta | Si Joshua lo aprueba (regla 7): HU-1.1 agrega «y los documentos obligatorios del programa»; HU-1.2 queda como «completar los faltantes, revisar los condicionales y enviar a la Dirección». Regenerar la propuesta y marcar como sustituida la nota del 4-dic |

**Veredicto de la revisión por módulo.** Las 21 historias de M1 a M6 cumplen sus criterios en el código, y HU-1.1 con
HU-1.2 funcionan como un solo paso: los documentos se suben al registrar, el acuse solo sale con todo completo, lo que
falta se avisa por correo y el envío a la Dirección sigue bloqueado con faltantes. Quedan dos detalles de
documentación y pruebas (Z-04 y Z-05), ninguno de comportamiento.

---

## Décima revisión: cierre de las últimas correcciones (5-dic-2026)

Commit nuevo `d87ae6a` sobre `32e18ed` («HU-1.1: conserva el mapa del registro tras HTMX, ajusta .env.ejemplo y
registra R-21»), con D-64, P-43 y R-21 en la bitácora, CP-19 en el avance y M-9 en el tablero. Toca 6 archivos:
`mapa_registro.js`, `.env.ejemplo`, `pruebas/e2e/test_recorridos.py`, bitácora, avance y tablero. **No cambia modelos
ni migraciones.** Los identificadores nuevos de la bitácora no se repiten.

### D10.1 Últimas correcciones contra lo hecho

| Punto | Estado | Verificado |
| --- | --- | --- |
| C-1 · Z-02 · mapa del registro | **Corregido** | `mapa_registro.js` inicia el mapa en `htmx:afterSettle` y solo cuando el reemplazo contiene `#mapa-municipio-registro` (cambiar el municipio, que solo recarga `#delegacion-municipio`, ya no reinicia el mapa). Recorrido nuevo `test_hu_1_1_el_mapa_del_registro_se_conserva_al_cambiar_de_programa`: cambia a MFS y a PEG y comprueba la clase `leaflet-container`, el contorno dibujado, el texto «Municipio marcado» y el acercamiento. Pasa en la batería |
| C-2 · Z-01 · `.env.ejemplo` | **Corregido** | `EFIRMA_PERMITIR_AC_PRUEBA=` vacía con su comentario. Comprobado en esta revisión con `docker compose config`: con el ejemplo tal cual, `"1"` en `pruebas` y en `web`; con `CARGAR_DEMO=0`, `"0"` en `web` y `"1"` en `pruebas` |
| C-3 · cargos del apartado I.3 en sociedades | **Supuesto anotado** | R-21 «Por decidir (cliente)», sin cambios de código, como se pidió. Falta enviar la pregunta a PROBOSQUE (C-5) |
| C-4 · prueba manual con `FLUJO_PRUEBA.md` | **Pendiente** | Ya se puede hacer: C-1 está corregido |
| C-5 · decisiones de Joshua | **Pendiente** | Fusión, subida, confirmación con PROBOSQUE y commit de este informe |

### D10.2 Observación

| ID | Prioridad | Qué pasa | Qué hacer |
| --- | --- | --- | --- |
| Z-03 | Baja | Y-03 se repitió: en la batería en paralelo volvió a caerse el proceso que corría `test_nucleo_volumen.py` («node down: Not properly terminated»). Ya van dos de tres corridas. Sola pasa (2 de 2, 5 min 7 s). Es la prueba más pesada y la caída apunta a memoria; no es un error del sistema | Sin cambiar código del sistema: en `docker/pruebas.sh`, correr esa prueba aparte, después de las rápidas en paralelo (por ejemplo, con una marca propia excluida de la corrida con `-n` y una línea más sin xdist). Así la batería completa deja de marcar una falla que no lo es |

### D10.3 Pruebas de la décima revisión

Corridas del 5 de diciembre de 2026 (21:00–21:13 h y después), sobre `d87ae6a`:

| Corrida | Resultado |
| --- | --- |
| Batería rápida en paralelo | **720 pasan, 1 falla** (7 min 59 s): se cayó el proceso de `test_nucleo_volumen.py` (Z-03) |
| `test_nucleo_volumen.py`, sola | **2 de 2 pasan** (5 min 7 s) |
| Recorridos de navegador | **42 de 42 pasan** (3 min 59 s), incluido el nuevo del mapa |
| Migraciones | «Coinciden con los modelos y se aplican desde cero» |
| Aviso `nucleo.W001` en la batería | No salió |
| `docker compose config` con `.env.ejemplo` | Como se esperaba (ver C-2) |

**Veredicto de la décima revisión.** C-1 y C-2 están corregidos y probados, y C-3 quedó como supuesto para el
cliente. En el código no queda nada pendiente de la auditoría. Falta la prueba manual con las guías (C-4), las
decisiones de Joshua (C-5) y, opcionalmente, separar la prueba de volumen en la batería (Z-03).

---

## Últimas correcciones para cerrar la auditoría

Estado al 5 de diciembre de 2026, rama `integracion-procesos-3fn`, punta `32e18ed`:

- La batería completa pasa sin fallas (721 de 721 y 41 de 41, novena revisión).
- Los hallazgos X-01 a X-04 y las observaciones Y-01 a Y-03 están cerrados.
- Cada programa tiene su guía del flujo completo en `datos_prueba_programas/<programa>/FLUJO_PRUEBA.md` (G-10,
  `32e18ed`), para la prueba manual final.

Quedan cinco puntos: dos de código, una pregunta al cliente, una prueba manual y las decisiones de Joshua. Se
recomienda hacerlos en este orden.

| # | Punto | Prioridad | Tipo | Quién |
| --- | --- | --- | --- | --- |
| C-1 | Z-02 · el mapa del registro se rompe al cambiar de programa | Media | Código | Equipo |
| C-2 | Z-01 · `.env.ejemplo` vuelve a encender el aviso de la AC de prueba | Baja | Configuración | Equipo |
| C-3 | Cargos del apartado I.3 en sociedades | Pregunta | Cliente | Joshua |
| C-4 | Prueba manual final con las guías `FLUJO_PRUEBA.md` | Alta | Pruebas | Equipo |
| C-5 | Fusión en `main`, subida, confirmación con PROBOSQUE y commit de este informe | Alta | Integración | Joshua |

### C-1 · Mapa del registro al cambiar de programa (Z-02)

- **Qué pasa.** Al cambiar de programa, tipo de persona, modalidad, refrendo o representante legal, HTMX reemplaza el
  formulario y `mapa_registro.js` crea el mapa en `htmx:afterSwap`. Enseguida, HTMX regresa al `<div>` del mapa las
  clases del HTML nuevo y borra las de Leaflet. El recuadro queda en blanco y las capas del mapa se van hacia arriba
  de la página.
- **Dónde.** `sistema/estaticos/js/mapa_registro.js`, línea 105.
- **Cambio.** Una línea: `document.body.addEventListener("htmx:afterSwap", boot);` pasa a
  `document.body.addEventListener("htmx:afterSettle", boot);`.

- **Prueba que hay que agregar.** Un recorrido de navegador con el identificador de la historia, por ejemplo
  `test_hu_1_1_el_mapa_del_registro_se_conserva_al_cambiar_de_programa` en `pruebas/e2e/`:
    1. Entrar como `del_amecameca` a `/recepcion/registrar/` y elegir el municipio Amecameca.
    2. Cambiar el programa (por ejemplo, a MFS y luego a PEG).
    3. Comprobar que `#mapa-municipio-registro` conserva la clase `leaflet-container`, que el contorno del municipio
       sigue dibujado y que el texto dice «Municipio marcado».
- **Ya comprobado en esta auditoría.** Con el cambio, después de cambiar de programa el `<div>` conserva
  `leaflet-container`, el municipio y el acercamiento; sin el cambio, el `<div>` queda sin clase.
- **Hecho cuando.** La prueba nueva y la batería completa pasan. Se anota en la bitácora con el siguiente número libre
  de `P` (hoy P-43) y en el avance.

### C-2 · `.env.ejemplo` y el aviso de la AC de prueba (Z-01)

- **Qué pasa.** `.env.ejemplo` trae `CARGAR_DEMO=1` y `EFIRMA_PERMITIR_AC_PRUEBA=0`. Quien lo copia a `.env` para la
  demostración, como pide el README, vuelve a ver el aviso `nucleo.W001` en la demostración y en las pruebas.
- **Dónde.** `sistema/.env.ejemplo`.
- **Cambio.** Dejar la línea como `EFIRMA_PERMITIR_AC_PRUEBA=` (vacía) y poner encima el comentario «Vacía = sigue a
  CARGAR_DEMO (1 en la demostración, 0 en producción). En producción, déjela en 0.».

- **Prueba.** Desde `sistema/`: `docker compose --env-file .env.ejemplo --profile pruebas config` debe mostrar
  `EFIRMA_PERMITIR_AC_PRUEBA: "1"` en `web` y en `pruebas`. Con `CARGAR_DEMO=0`, `web` debe mostrar `"0"`.
- **Hecho cuando.** La salida coincide y la prueba de X-03 (`test_hu_3_3_aviso_arranque_…`) sigue pasando.

### C-3 · Cargos del apartado I.3 en sociedades (pregunta al cliente)

- **Qué dicen los formatos.** FO-PB-501-A (v15) y FO-PB-501-B (v6) piden en el apartado I.3 el nombre y los dos
  apellidos de la persona solicitante o Presidente(a), del Secretario(a), del Tesorero(a) y de la segunda persona
  beneficiaria, y al final tres firmas con nombre y cargo.
- **Qué hace el sistema.** Pide Presidencia, Secretaría y Tesorería, con CURP, solo a los **núcleos agrarios**. La
  segunda persona beneficiaria se pide en CC, MFS, PS, RHF y PSAHEM. Las personas jurídico colectivas (sociedades)
  registran a su representante legal, pero no esos tres cargos.
- **Pregunta para PROBOSQUE.** ¿Las sociedades también deben capturar Presidente(a), Secretario(a) y Tesorero(a), o
  esas filas solo aplican a núcleos agrarios?
- **Mientras no respondan.** No cambiar el código. Anotarlo en la bitácora como supuesto («solo núcleos agrarios»)
  con estado «Por decidir».

### C-4 · Prueba manual final con las guías de flujo

- **Qué hacer.** Con el sistema recién cargado (`docker compose down -v` y `docker compose up --build`), recorrer
  `FLUJO_PRUEBA.md` de cada programa: parte 1 (solicitud nueva hasta el acta) y parte 2 (del Comité al cierre).
  Hacerlo **después de C-1**, porque la parte 1 pasa por el mapa del registro.
- **Qué anotar.** Cada diferencia con el «Estado esperado»: programa, paso, usuario, folio, mensaje y captura.
- **Hecho cuando.** Los seis programas se recorren sin diferencias o con sus diferencias anotadas como hallazgos
  nuevos en la «Sección a corregir».

### C-5 · Decisiones de Joshua

1. Autorizar la fusión de `integracion-procesos-3fn` en `main` (y dejar `prototipos` igual que `main`) y la subida a
   GitHub.
2. Confirmar con PROBOSQUE las decisiones tomadas en su nombre (R-1, M-06, A-06, M-09, B-04, B-07 y N-05), la
   revisión satelital como apoyo (no está en las ROP) y la pregunta de C-3.
3. ~~Indicar cuándo se commitea este informe~~: ya está en la rama (W-42); entra a `main` con la fusión.

### Lista de comprobación final

- [x] C-1: `mapa_registro.js` con `htmx:afterSettle` y su recorrido de navegador en verde (`d87ae6a`)
- [x] C-2: `EFIRMA_PERMITIR_AC_PRUEBA` vacío en `.env.ejemplo`, comprobado con `docker compose config` (`d87ae6a`)
- [x] Batería completa después de C-1 y C-2: 720 de 721 (la otra pasa sola, Z-03), 42 de 42 y migraciones
- [ ] C-3: supuesto anotado en la bitácora (R-21, hecho); falta enviar la pregunta a PROBOSQUE
- [ ] C-4: los seis `FLUJO_PRUEBA.md` recorridos a mano
- [ ] C-5: fusión, subida, confirmaciones y commit del informe autorizados por Joshua
- [ ] Z-03 (opcional): correr `test_nucleo_volumen.py` aparte en `docker/pruebas.sh`

---

## Novena revisión: cierre de la octava (5-dic-2026)

Commit nuevo `acceab0` sobre `27abf1c` («HU-1.1 y HU-3.3: cerrar observaciones de octava auditoría»), registrado como
D-63 en la bitácora. Toca 12 archivos: `nucleo/apps.py`, `probosque/settings.py`, `recepcion/servicios.py`,
`docker-compose.yml`, `.env.ejemplo`, dos archivos de pruebas y documentación. **No agrega migraciones ni cambia
modelos.**

### N9.1 Observaciones de la octava revisión contra lo hecho

| Observación | Estado | Verificado en el código |
| --- | --- | --- |
| Y-01 · aviso de la AC de prueba en la demostración | **Corregido** (ver Z-01) | Variable nueva `EFIRMA_PERMITIR_AC_PRUEBA` (`settings.py`; por omisión igual a `CARGAR_DEMO`). El aviso `nucleo.W001` y el del arranque salen solo con `DEBUG=False`, sin permiso y con AC de prueba. `docker-compose.yml` la pone en 1 en la demostración (sigue a `CARGAR_DEMO`) y en las pruebas. En la batería de esta revisión **ya no salió el aviso**. La prueba de X-03 cubre ahora el caso con permiso |
| Y-02 · `on_commit` sin `robust=True` | **Corregido** | `transaction.on_commit(…, robust=True)` y, además, un `try/except` con registro del error al crear la `Notificacion` (`recepcion/servicios.py`). Prueba nueva `test_hu_1_1_aviso_faltantes_on_commit_robusto_…`: si falla la notificación, la solicitud queda registrada, con su aviso, y el correo sale |
| Y-03 · caída en paralelo de `test_nucleo_volumen.py` | **Sin cambios, como se pidió** | En la batería de esta revisión pasó dentro de la corrida en paralelo |

### N9.2 Observaciones nuevas

| ID | Prioridad | Qué pasa | Dónde | Qué hacer |
| --- | --- | --- | --- | --- |
| Z-01 | Baja | `.env.ejemplo` trae `CARGAR_DEMO=1` (demostración) junto con `EFIRMA_PERMITIR_AC_PRUEBA=0` (producción). Si alguien lo copia a `.env` para la demostración, como dice el README, Compose toma ese 0: el aviso vuelve a salir en la demostración y en las pruebas. Comprobado con `docker compose --env-file .env.ejemplo config`: queda `EFIRMA_PERMITIR_AC_PRUEBA: "0"` en `web` y en `pruebas`. No rompe nada; es Y-01 otra vez cuando hay `.env` | `sistema/.env.ejemplo` | Dejar `EFIRMA_PERMITIR_AC_PRUEBA=` vacío en el ejemplo (Compose usa entonces su valor por omisión, que sigue a `CARGAR_DEMO`) y explicar en el comentario que en producción va en 0 |
| Z-02 | Media | **Bug del mapa del registro (reportado el 5-dic).** Al cambiar de programa (o de tipo de persona, modalidad, refrendo o representante legal), HTMX reemplaza el formulario y `mapa_registro.js` vuelve a crear el mapa en `htmx:afterSwap`. Después, en su paso de asentado (*settle*), HTMX le regresa al `<div>` del mapa las clases del HTML nuevo y borra las que Leaflet acababa de poner (`leaflet-container …`). El mapa queda sin su CSS: el recuadro se ve en blanco y sus capas, con posición absoluta, se salen hacia arriba de la página. Reproducido con el navegador de pruebas: antes del cambio el `<div>` tiene `leaflet-container`; después queda sin clase. El mapa del registro solo existe en esta rama (no está en `main`) | `sistema/estaticos/js/mapa_registro.js:105` | Escuchar `htmx:afterSettle` en lugar de `htmx:afterSwap` (comprobado: con ese cambio el mapa conserva sus clases, el municipio y el acercamiento) y agregar un recorrido de navegador que cambie de programa y revise el mapa |

### N9.3 Pruebas de la novena revisión

Corridas del 5 de diciembre de 2026, de día (13:51–14:03 h), sobre `acceab0`:

| Corrida | Resultado |
| --- | --- |
| Batería rápida en paralelo | **721 de 721 pasan** (7 min 29 s), incluidas `test_nucleo_volumen.py` y `test_sprint_2_recorrido_completo.py[MFS]` |
| Recorridos de navegador | **41 de 41 pasan** (3 min 59 s) |
| Migraciones | «Coinciden con los modelos y se aplican desde cero» |
| Aviso `nucleo.W001` en la batería | **No salió** (en la octava salía dos veces) |

**Veredicto de la novena revisión.** Y-01 y Y-02 están cerrados y probados; Y-03 no se repitió. Por primera vez la
batería completa pasa sin ninguna falla. Quedan Z-01 (menor), Z-02 (bug del mapa del registro, reportado después de la corrida) y lo que decide Joshua.

---

## Octava revisión: cierre de la séptima (5-dic-2026)

Commit nuevo `27abf1c` sobre `5a692ef` («HU-1.1 y HU-3.3: cerrar séptima auditoría»), registrado como D-62 en la
bitácora, CP-16 en el avance y M-7 en el tablero. Toca 32 archivos: código en `recepcion/servicios.py`,
`nucleo/apps.py` y `nucleo/firma_electronica.py`; configuración y documentación; datos de prueba regenerados; y dos
archivos de pruebas. **No agrega migraciones ni cambia modelos.**

### O.1 Hallazgos de la séptima revisión contra lo hecho

| Hallazgo | Estado | Verificado en el código |
| --- | --- | --- |
| X-01 · correo dentro de la transacción | **Corregido** | El envío y la `Notificacion` pasan a una función que se registra con `transaction.on_commit` (`recepcion/servicios.py:586-624`). La vista no está dentro de otra transacción (no hay `ATOMIC_REQUESTS`), así que el mensaje de pantalla («se envió» o «imprímalo») ya lee el resultado real. Dos pruebas nuevas en `test_hu_1_1.py`: si el registro falla no sale correo, y durante el envío ya no hay transacción abierta |
| X-02 · criterio de R-1 en HU-1.1 | **Corregido** | Criterio 2 de HU-1.1 en `modelo.json`, nota en `CAMBIOS_HU.md` y propuesta regenerada (`CONTEXTO.md`, matriz y PDF); la prueba es la misma de X-01 (`test_hu_1_1_criterio_r1_…`) |
| X-03 · AC de prueba por omisión | **Corregido** | Revisión de sistema `nucleo.W001` y aviso en el arranque cuando `DEBUG=False` y `EFIRMA_AC_DIR` apunta a una AC de prueba (`nucleo/apps.py`, `es_ac_de_prueba` en `nucleo/firma_electronica.py`); producción explicada en `.env.ejemplo`, `sistema/README.md` y la guía de inicio; queda una sola copia de la AC (`firma_electronica/ac_prueba/`) y ninguna referencia a la copia borrada. Prueba nueva en `test_cambios_procesos.py` (`test_hu_3_3_aviso_arranque_…`) |
| X-04 · regla de visita desde el inicio | **Atendido** | Nota de puesta en marcha en `formularios_programas.json`, `sistema/README.md` y la guía de inicio: apagar la regla (`"no"`) mientras se registran las visitas de una base existente |
| 0-n · prueba MFS en paralelo | **Atendido** | En la corrida de día de M-7 y en la de esta revisión, el recorrido del sprint 2 con MFS pasa dentro de la batería |
| 0-o · actualización y reversibilidad | **Reportado por el equipo** | D-62 y M-7 reportan la prueba repetida de día (09:46–10:09 h) con los mismos conteos (52, 485, 29, 14, 521, 4 y 45). **No se repitió en esta revisión**: el commit no agrega migraciones, así que el resultado de la séptima sigue valiendo |

### O.2 Observaciones nuevas

| ID | Prioridad | Qué pasa | Dónde | Qué hacer |
| --- | --- | --- | --- | --- |
| Y-01 | Baja | El aviso de la AC de prueba sale también en la demostración y en las pruebas: `docker-compose.yml` usa `DJANGO_DEBUG=0` por omisión y monta la AC de prueba, así que el aviso aparece en cada arranque y en cada corrida (salió dos veces en la batería). Si siempre sale, el equipo se acostumbra a ignorarlo y pierde su valor en producción | `nucleo/apps.py`, `docker-compose.yml` | Callarlo en la demostración (por ejemplo, con `CARGAR_DEMO=1` o con una variable explícita) o dejar escrito en la guía que en la demostración es esperado |
| Y-02 | Baja | La función de `on_commit` se registra sin `robust=True`. Si falla al crear la `Notificacion` después de guardar, la persona ve un error aunque la solicitud ya quedó registrada (y el correo quizá ya salió) | `recepcion/servicios.py:624` | Usar `transaction.on_commit(…, robust=True)` (Django 5.0 o posterior) o atrapar el error y dejarlo en el registro |
| Y-03 | Obs. | En la batería en paralelo se cayó el proceso que corría `test_nucleo_volumen.py` («node down: Not properly terminated»). Sola pasa (2 de 2, 4 min 32 s). Es la prueba más pesada; por el tipo de caída apunta a memoria de los procesos en paralelo, no al código | `pruebas/test_nucleo_volumen.py` | No cambiar el código. Si se repite, correrla aparte de la batería en paralelo o con menos procesos |

### O.3 Pruebas de la octava revisión

Corridas del 5 de diciembre de 2026, de día (10:41–10:54 h y después), sobre `27abf1c`:

| Corrida | Resultado |
| --- | --- |
| Batería rápida en paralelo | **719 pasan, 1 falla** (7 min 36 s): se cayó el proceso de `test_nucleo_volumen.py` (Y-03); pasa `test_sprint_2_recorrido_completo.py[MFS]` |
| `test_nucleo_volumen.py`, sola | **2 de 2 pasan** (4 min 32 s) |
| Recorridos de navegador | **41 de 41 pasan** (4 min 27 s) |
| Migraciones | «Coinciden con los modelos y se aplican desde cero» |

**Veredicto de la octava revisión.** Los cuatro hallazgos de la séptima están cerrados y comprobados en el código.
Las observaciones Y-01 a Y-03 son menores y no impiden la integración. Lo que queda es de Joshua: autorizar la
fusión y la subida, confirmar las decisiones con PROBOSQUE y decidir cuándo commitear este informe.

---

## Séptima revisión: rama `integracion-procesos-3fn` (5-dic-2026)

Rama nueva desde `main` (`52628d7`) con 5 commits:

| Commit | Qué hace |
| --- | --- |
| `5cd1492` | Fusión de `cambios-en-procesos` sobre la base 3FN, con 4 migraciones aditivas |
| `f07af78` | W-01 a W-04 y decisiones R-1, M-06 y B-07 |
| `573808a` | Cambio 1: visita de campo |
| `e17e5da` | Cambio 2: revisión satelital |
| `5a692ef` | Documentación, diseño de persistencia (68 tablas), propuesta, datos de prueba y cierre BD.6 |

Nada está fusionado en `main` ni subido a GitHub (mensaje M-6 del tablero).

### S.1 Plan de trabajo contra lo hecho

| Paso del plan | Estado | Verificado en el código |
| --- | --- | --- |
| 1 · Integración sobre la 3FN (P-01 a P-03) | **Hecho** | La rama parte de `52628d7`. Las migraciones de la rama vieja se borraron y quedan **6 nuevas, solo aditivas**: `nucleo 0016`, `contrato 0009`, `recepcion 0004` y `0005`, y `ejecucion 0007` y `0008`, con 26 `AddField` y 6 `CreateModel`, sin borrar ni renombrar nada. Ninguna migración de `main` cambió. Los campos de firma pasaron a `Contrato` (`firma_tipo`, `firma_cadena_original`, `firma_sello`, `firma_certificado_serie` y `firma_certificado_pem`) y los elementos de formalización a `nucleo.Documento`. Se conserva el periodo de los programas de `main` (`registrar_solicitud` rechaza fuera de periodo; la ventanilla usa `Ejercicio.en_vigor_el`) |
| P-02 · Bitácora | **Hecho** | D-46 a D-50 de la rama pasaron a D-52 a D-56; las rondas nuevas son D-57 a D-61. **No hay identificadores repetidos** |
| 2 · W-01 a W-04 | **Hecho** | W-01: el contrato lee `representante_curp` y `representante_rfc`. W-02: la segunda persona beneficiaria solo firma con sustitución aprobada. W-03: `EFIRMA_AC_DIR` vacío por omisión en `settings.py`, con la AC de prueba montada en `docker-compose.yml` (ver X-03). W-04: encabezado del registro corregido |
| 3 · R-1 | **Hecho** (ver X-01 y X-02) | Registro con faltantes: folio, estado «recibida», «Aviso de documentación faltante» en PDF con 5 días hábiles (sin pasar del cierre de la convocatoria), envío por correo (`EmailMessage` con el PDF adjunto) y `Notificacion` con medio «correo». Si el envío falla, queda pendiente para entregarlo impreso. El acuse de recepción se emite solo al completar dentro del plazo (`revisar_requisito`); fuera de plazo no se emite y el envío a la Dirección queda bloqueado. Envío por SMTP con variables de entorno y consola en desarrollo. Correo obligatorio en PEG |
| 3 · M-06 y B-07 | **Hecho** | Se quitó la condición a PS-REQ-15, PS-REQ-16 y RHF-REQ-15; se quitó `pagada → vale_entregado` del flujo y de `contrato/planta.py` |
| 4 · Cambio 1 | **Hecho** (ver X-04) | `VisitaCampo` con historial; servicios para subir el terreno declarado, asignar y reasignar técnico y registrar el resultado (traslape y diferencia contra lo declarado); `requisitos_terreno` por programa (CC-REQ-13, MFS-REQ-17, RHF-REQ-22 y 23, PSA-REQ-12; PS y PEG sin requisito, se sube en la pestaña); panel «Visitas por realizar»; el dictamen técnico exige la visita verificada (`antes_de_dictamen`) y muestra sus datos. Criterio nuevo de HU-1.3 en `modelo.json` |
| 5 · Cambio 2 | **Hecho** | `RevisionSatelital` con historial; `ejecucion/satelital.py` lee los rásters por líneas de barrido con el GDAL de GeoDjango, sin numpy ni servicios externos; reglas en `datos/ejecucion.json`; solo CC, PS, RHF y PSAHEM; nunca cambia el estado ni el pago; se confirma al registrar la verificación en campo; si no hay rásters, avisa sin fallar. Rásters montados de solo lectura. Pruebas con rásters sintéticos |
| 6 · Historias y documentos | **Casi completo** | `modelo.json` (HU-1.3), la propuesta y la matriz regeneradas, `CAMBIOS_HU.md`, el manual, la guía, el README, `datos_prueba_programas/` y el tablero (M-6). Falta el criterio de R-1 en HU-1.1 (X-02) |
| 7 · Diseño | **Hecho** | `modelo_datos.md` y `.mmd`, `persistencia_datos.json`, `Diseno_capa_de_persistencia.pdf`, `Modelo_relacional.html` y diagramas ER, con 68 tablas |
| 8 · Pruebas de día | **Pendiente** | Ver S.3 |

### S.2 Hallazgos de la séptima revisión

| ID | Severidad | Hallazgo | Dónde | Corrección |
| --- | --- | --- | --- | --- |
| X-01 | Media | El correo del aviso de faltantes se envía **dentro de la transacción** del registro. Si algo falla después del envío, la persona recibe un aviso con un folio que no existe. Además, un SMTP lento deja abierta la transacción de la base | `recepcion/servicios.py`: el bloque `transaction.atomic()` de la línea 428 incluye `_enviar_aviso_faltantes_correo` (líneas 157 a 196 y 580) | Mandar el correo con `transaction.on_commit(...)`, después de guardar, y registrar ahí la notificación (enviada o pendiente de entregar impresa); prueba con un error forzado después del envío |
| X-02 | Baja | El cambio de R-1 (el acuse de recepción solo con la documentación completa y el aviso por correo) no quedó como criterio de HU-1.1 en `modelo.json`; solo está descrito en `CAMBIOS_HU.md` | `sistema/especificacion/modelo.json` | Agregar el criterio a HU-1.1, regenerar la propuesta (`actualizar_propuesta.py`) y agregar su prueba `test_hu_1_1_…` (regla 7) |
| X-03 | Baja | El `docker-compose.yml`, que es el único y sirve para todo, monta y confía en la AC de prueba por omisión (`EFIRMA_AC_DIR: ${EFIRMA_AC_DIR:-/srv/ac_prueba}`) también en el servicio `web`. Un despliegue con ese archivo sin la variable aceptaría certificados de prueba. Además, la AC de prueba está dos veces en `datos_prueba_programas/firma_electronica/` (en la raíz y en `ac_prueba/`) | `sistema/docker-compose.yml`; `datos_prueba_programas/firma_electronica/` | Documentar en `.env.ejemplo` y en el README que en producción se define `EFIRMA_AC_DIR` con las AC del SAT, o avisar en el arranque con `DEBUG=False` si apunta a `/srv/ac_prueba`. Dejar una sola copia de la AC |
| X-04 | Observación | La regla «visita verificada antes del dictamen» quedó **encendida desde el inicio** (`exigir_visita_verificada: "antes_de_dictamen"` en `por_omision`). En una base que ya tenga expedientes validados sin visita, no se podrán dictaminar hasta registrarla. El plan (BD.4) sugería encenderla después de registrar las visitas | `datos/formularios_programas.json` | En la demostración no afecta (`cargar_demo` crea las visitas). En una base real: cargar las visitas pendientes o encender la regla después |

### S.3 Pruebas de la séptima revisión

Corridas del 5 de diciembre de 2026 sobre la punta `5a692ef`, con la imagen de pruebas reconstruida:

| Corrida | Resultado |
| --- | --- |
| `makemigrations --check --dry-run` | Sin migraciones pendientes |
| `showmigrations` (nucleo, recepcion, contrato y ejecucion) | Una sola cadena por aplicación: las de `main` y, encima, las 6 nuevas (`nucleo 0016`, `recepcion 0004` y `0005`, `contrato 0009`, `ejecucion 0007` y `0008`) |
| Batería rápida en paralelo | **716 pasan, 1 falla** (18 min 16 s): el recorrido del sprint 2 con MFS (`test_sprint_2_recorrido_completo.py`) |
| La que falló, sola | **Pasa** (14 s) |
| Recorridos de navegador | **41 de 41 pasan** (11 min 44 s; uno más que antes, el de la visita de campo en el recorrido del sprint 1) |

**Lectura.**

- Coincide con lo que reporta el mensaje M-6 del tablero: 717 rápidas y 41 recorridos.
- La única falla es del mismo tipo que en todas las corridas: solo en paralelo, de madrugada (05:30 h), y pasa sola.
- **No se repitió aquí** la verificación de actualización y reversibilidad sobre el respaldo de la 3FN que reporta
    M-6 (conteos 52, 485, 29, 14, 521, 4 y 45). Las migraciones solo agregan, lo que hace muy bajo el riesgo, pero
    conviene repetir esa prueba de día junto con la batería.

---

## Lo que falta para cerrar la auditoría

Al cierre de la novena revisión (5-dic-2026, rama `integracion-procesos-3fn`, punta `acceab0`):

- el plan de trabajo está **hecho**, incluidas las pruebas de día;
- las decisiones están **implementadas**;
- la base está **sobre la 3FN**, con 68 tablas y solo migraciones aditivas;
- las 26 historias cumplen sus criterios y las 16 notas de revisión se atienden;
- los hallazgos X-01 a X-04 y las observaciones Y-01 a Y-03 están **cerrados**;
- la batería completa pasa **sin fallas** (721 de 721 y 41 de 41).

Ya hecho desde la séptima revisión:

| # | Qué faltaba | Estado |
| --- | --- | --- |
| 1 | X-01: correo del aviso de faltantes después de guardar | Hecho (`27abf1c`) |
| 2 | X-02: criterio de R-1 en HU-1.1, propuesta y prueba | Hecho (`27abf1c`) |
| 3 | X-03: configuración de `EFIRMA_AC_DIR` en producción, aviso al arrancar y una sola AC de prueba | Hecho (`27abf1c`) |
| 4 | X-04: guía de puesta en marcha de la regla de visita | Hecho (`27abf1c`) |
| 5 | Batería completa y recorridos de navegador de día | Hecho (M-7, octava y novena revisión) |
| 6 | Recorrido del sprint 2 con MFS dentro de la batería | Hecho: pasa en las tres corridas de día |
| 7 | Actualización y reversibilidad sobre la copia de la base 3FN | Hecho según D-62 y M-7 (no repetido aquí; los commits posteriores no agregan migraciones) |
| 8 | Y-01: que el aviso de la AC de prueba no salga en la demostración | Hecho (`acceab0`), salvo Z-01 |
| 9 | Y-02: `on_commit` robusto | Hecho (`acceab0`) |
| 10 | Y-03: vigilar `test_nucleo_volumen.py` en paralelo | Pasó en la novena revisión |

Solo falta lo siguiente (detalle en «Últimas correcciones»; C-1, C-2, Z-01 y Z-02 ya quedaron en `d87ae6a`):

| # | Qué falta | Tipo | Quién |
| --- | --- | --- | --- |
| 1 | **C-4:** prueba manual con las seis guías `FLUJO_PRUEBA.md` (sistema recién cargado) | Pruebas | Equipo |
| 1-b | **Z-04:** agregar `test_hu_2_1_trazabilidad` (regla 8) | Pruebas | Equipo |
| 1-c | **Z-05:** reflejar en `modelo.json` la unión de HU-1.1 y HU-1.2, con su propuesta y su nota en `CAMBIOS_HU.md` | Historias | Joshua decide; equipo |
| 2 | **Z-03 (opcional):** correr `test_nucleo_volumen.py` aparte de la corrida en paralelo, en `docker/pruebas.sh` | Pruebas | Equipo |
| 3 | Autorizar la fusión de `integracion-procesos-3fn` en `main`, dejar `prototipos` igual y subir a GitHub | Integración | Joshua |
| 4 | Confirmar con PROBOSQUE las decisiones tomadas en su nombre (R-1, M-06, A-06, M-09, B-04, B-07 y N-05), la revisión satelital como apoyo (no está en las ROP) y la pregunta de R-21 (cargos del apartado I.3 en sociedades) | Cliente | Joshua |
| 5 | ~~Commitear este informe~~: **hecho en `integracion-procesos-3fn`** junto con las preguntas pendientes (W-42); llega a `main` con la fusión | Repositorio | Equipo |

--- | --- | --- | --- |
| 0 | **Guía de trabajo:** ver «Últimas correcciones» (C-1 a C-5), con el cambio exacto y la prueba de cada punto | — | — |
| 1 | **Z-02 (media):** corregir el mapa del registro al cambiar de programa: `htmx:afterSettle` en lugar de `htmx:afterSwap` en `mapa_registro.js`, con su recorrido de navegador | Código | Equipo |
| 1-b | **Z-01 (opcional):** dejar vacío `EFIRMA_PERMITIR_AC_PRUEBA` en `.env.ejemplo` para que copiarlo no vuelva a encender el aviso en la demostración | Configuración | Equipo |
| 2 | Autorizar la fusión de `integracion-procesos-3fn` en `main`, dejar `prototipos` igual y subir a GitHub | Integración | Joshua |
| 3 | Confirmar con PROBOSQUE las decisiones tomadas en su nombre (R-1, M-06, A-06, M-09, B-04, B-07 y N-05) y la revisión satelital como apoyo (no está en las ROP) | Cliente | Joshua |
| 4 | Commitear este informe (`AUDITORIA_HU_cambios_en_procesos.md` y `.pdf`) cuando Joshua lo indique | Repositorio | Equipo |

---

## Decisiones del 5 de diciembre de 2026

Respuestas del equipo a las decisiones pendientes. Cada una debe quedar en la bitácora con su estado al
implementarla. Las del cliente se anotan como «Aceptado (decisión del equipo; confirmar con PROBOSQUE)».

### Decisiones del cliente

| ID | Decisión | Qué implica en el sistema |
| --- | --- | --- |
| R-1 | «Cuando se registra… de una vez pida los documentos, para que si le falta algo, no termine el proceso; **el acuse solo se da si se entregó los archivos**» | **Se cumple desde `f07af78`** (rama de integración), con la decisión del 5-dic: se registra con faltantes (folio y 5 días hábiles, como dicen las ROP), se manda por correo el aviso con lo que falta y **el acuse de recepción solo se emite con todo completo** | Sí (ver X-01 y X-02) |
| M-06 | Las actas de elección del comisariado y de incorporación al programa se piden **siempre** al núcleo agrario, en CC, PS, RHF, PSAHEM y MFS (anexo FO-PB-501-A, IV.5 y IV.6) | En `reglas/PS.json` y `reglas/RHF.json`, quitar la `condicion` de representante legal a PS-REQ-15 y 16 y a RHF-REQ-15, y sacarlos de `requisitos_representante_legal` en `formularios_programas.json`. CC, PSAHEM y MFS ya las piden siempre. Renglón R en la bitácora |
| A-06 | e.firma **opcional**, como hoy, en el acuse y en el contrato. La consulta de revocación ante el SAT queda fuera de alcance en operación local | Sin cambios de código; dejarlo en la bitácora y en el manual |
| M-09 | Se **mantiene el supuesto** «SOLICITUD-PEG» con su declaratoria hasta que PROBOSQUE entregue su formato | Renglón en la bitácora como supuesto aceptado |
| B-04 | MFS-REQ-17 acepta **shapefile, GeoJSON y KML** | Sin cambios; supuesto aceptado en la bitácora |
| B-07 | **Se quita** la entrega del Vale de Planta después del primer pago en PS y RHF | Quitar la transición `pagada → vale_entregado` de `datos/flujo_tramite.json` y `pagada` de `ESTADOS_CON_CONTRATO` y de `emitir_vale` (`contrato/planta.py`); cambiar la prueba `test_hu_3_4_…_vale_tras_primera_ministracion_ps`; ajustar el manual (5.4) y las guías de datos de prueba |
| N-05 | El cotejo con el Listado de Incumplidas alcanza a **todos**, como hoy: titular, Guardabosque, segunda persona beneficiaria, comisariado y representante | Sin cambios; se registra la decisión |

**Cómo queda R-1:**

1. **Registro en ventanilla.**
      - Se puede registrar aunque falten documentos obligatorios, marcados «Faltante».
      - Se genera el **folio** y el expediente queda «Solicitud recibida» con faltantes.
      - **No se emite el acuse de recepción.**
2. **Aviso por correo electrónico.**
      - Al registrar con faltantes, el sistema genera el «Aviso de documentación faltante» en PDF. Lleva el folio, la
          lista de lo que falta con su motivo y la fecha límite: 5 días hábiles desde la recepción, sin pasar del cierre
          de la convocatoria.
      - Lo envía al correo de la persona: el del FO-PB-502, que su aviso de privacidad designa para notificaciones. En
          PEG, donde no hay FO-PB-502, al correo de contacto del registro, que pasa a ser obligatorio.
      - Se registra la fecha y hora del envío como notificación del núcleo (`Notificacion` con medio «correo»), con
          trazabilidad.

3. **Al completar.** Cuando la Delegación marca como entregados todos los obligatorios dentro del plazo, el sistema
      emite el **acuse de recepción**.

4. **Si no completa.**
      - Al vencer el plazo, la Delegación tiene por desechada la solicitud con su motivo (la transición ya existe).
      - El envío a la Dirección sigue bloqueado mientras haya faltantes.
5. **Envío de correo.** Hoy el sistema **no envía correos**. Hay que configurar el envío de Django:
      - en producción, SMTP con variables de entorno, sin credenciales en el repositorio (regla 5);
      - en desarrollo, que los correos se escriban en la consola o en archivos;
      - en las pruebas, el backend en memoria.
      - Si el envío falla, el aviso queda generado y la pantalla dice que se debe entregar impreso.
6. **Historias.** HU-1.1 gana el criterio «el acuse de recepción solo se emite con la documentación completa; si
      falta, se envía por correo el aviso con la fecha límite». Por la regla 7 va en `modelo.json`, en la propuesta y en
      `CAMBIOS_HU.md`. R-12 vuelve a aplicarse; la nota R-1 queda atendida con este criterio.

### Decisiones de código y de procesos

| ID | Decisión | Qué implica |
| --- | --- | --- |
| W-02 | La segunda persona beneficiaria **solo firma el contrato si hay una sustitución aprobada** por el Comité (HU-6.1) | Quitarla de `_identidades_firmantes_contrato` salvo con sustitución aprobada; prueba `test_hu_3_3_…` |
| W-03 | La AC de prueba **solo en desarrollo y pruebas** | Mover `ac_prueba_probosque.cer` a `datos_prueba_programas/firma_electronica/`; `EFIRMA_AC_DIR` vacío por omisión; configurarla solo en el `docker-compose.yml` de desarrollo y pruebas |
| Cambio 1 | **Se aprueba** la visita de campo con técnico del catálogo (sin perfil). La visita «Verificado» se exige **antes del dictamen técnico**; el envío a la Dirección no la exige | `exigir_visita_verificada: "antes_de_dictamen"` en `formularios_programas.json`; `dictamen/tecnico.py` rechaza el dictamen sin visita verificada. Detalle en la propuesta |
| Cambio 2 | **Se aprueba** la revisión satelital preliminar, **antes de la verificación en campo** (HU-4.2), solo como apoyo | Detalle en la propuesta |

### Decisiones de integración y diseño

| ID | Decisión | Qué implica |
| --- | --- | --- |
| P-01 | Verificar si la base de la rama es una ampliación de la base 3FN; si no lo es, **usar la 3FN y agregar de forma limpia** lo nuevo o lo que se quitó | **Verificado: no lo es** (sección siguiente). Se integra sobre la 3FN con el plan de abajo |
| P-02 | Renumerar D-46 a D-50 de la rama como **D-52 a D-56**; D-51 se queda | Corregir sus menciones en `AVANCE.md`, `CAMBIOS_HU.md`, `AGENTS.md` (mensajes M-2 y M-3) y el código |
| P-03 | **Regenerar** las migraciones de la rama con `makemigrations` sobre la base consolidada | Una migración por aplicación después de las de `main` |
| Paso 4 | Regenerar el diseño de persistencia, historias e interfaces y `modelo_datos.md` **después de integrar** | Una sola vez, sobre la base 3FN ya con las adiciones |

---

## Verificación de la base de datos de la rama (P-01)

**Resultado: la base de la rama no está sobre la 3FN.**

| Versión | Commit | Tablas propias (`sistema/docs/modelo_datos.md`) |
| --- | --- | --- |
| `main` cuando nació la rama | `b143729` (1-dic) | 78 |
| Rama `cambios-en-procesos` | `42688a5` | **79** (las 78 anteriores + `Tecnico`) |
| `main` actual | `52628d7` | **65** (consolidación 3FN, D-50 de `main`, integrada el 2-dic) |

La rama nació el 1-dic, antes de la consolidación. Sus migraciones (`nucleo 0013` a `0016`, `contrato 0006` a `0008`,
`recepcion 0004` y `ejecucion 0005`) se apoyan en las 78 tablas anteriores.

**Lo que la rama agrega a la base.** No quita ninguna tabla ni campo:

| Aplicación | Adición en la rama | Cómo queda sobre la 3FN de `main` |
| --- | --- | --- |
| `nucleo` | Tabla nueva `Tecnico` (con su relación a `Programa` y su historial) | Igual: tabla nueva |
| `nucleo` | `Usuario.rfc` y `Usuario.curp` | Igual |
| `nucleo` | `Expediente.datos_solicitud` (JSON) | Igual |
| `nucleo` | `Acuse`: `firmado_electronicamente`, `cadena_original`, `sello_digital`, `certificado_serie`, `certificado_pem`, `firmante_nombre`, `firmante_rfc_curp` y `fecha_firma` | Igual: `Acuse` no cambió en la 3FN |
| `contrato` | `FirmaContrato`: `tipo_firma`, `cadena_original`, `sello_digital`, `certificado_serie` y `certificado_pem` | **Cambia:** en la 3FN, `FirmaContrato` y `SinFirma` se integraron en `Contrato` (C2). Los cinco campos pasan a `Contrato` (por ejemplo, `firma_tipo`, `firma_cadena_original`, `firma_sello`, `firma_certificado_serie` y `firma_certificado_pem`), junto a `firmado_en`, `firmante` y `huella_firma` |
| `recepcion` | `Poligono.tecnico` | Igual |
| `ejecucion` | `Verificacion.tecnico` | Igual |

**Código de la rama que usa modelos que la 3FN ya no tiene.** Hay que adaptarlo al integrar:

| Modelo que ya no existe en `main` | Dónde está ahora (D-50 de `main`) | Archivos de la rama que lo usan |
| --- | --- | --- |
| `FirmaContrato`, `SinFirma` | Campos de `contrato.Contrato` (C2) | `contrato/firma.py`, `contrato/models/firma.py`, `contrato/models/__init__.py`, `contrato/vistas/firma.py` |
| `ElementoFormalizacion` | `nucleo.Documento` con `tipo`, `clave` y `datos` (C1) | `contrato/firma.py`, `contrato/models/firma.py`, `contrato/vistas/firma.py` |
| `Vivero` | `nucleo.Unidad` con `tipo='vivero'` (C5) | `contrato/planta.py`, `contrato/models/__init__.py`, `nucleo/models.py`, `pagos/demo.py` |
| `RevisionPropiedad` | Integrada en `dictamen.DictamenJuridico` (C4) | `dictamen/juridico.py` |
| `ComprobanteCuenta` | `nucleo.Documento` (C1) | `pagos/vistas/solicitudes.py` |
| `Cheque` | Integrado en `pagos.Pago` (C3) | `nucleo/demo.py` |

**Lo que trae `main` y hay que conservar al integrar:**

- la identidad visual (D-46 y D-48 de `main`);
- los periodos de los programas en la ventanilla (D-47 de `main`): `registrar_solicitud` rechaza antes del inicio o
    después del fin;

- los avisos plegables (D-49 de `main`);
- la batería de pruebas acortada (W-40);
- los documentos de prueba con apariencia real (W-41).

---

## Plan de trabajo con las decisiones

En este orden; cada paso es un commit verificado (regla 3), y la integración la autoriza Joshua.

1. **Integración limpia sobre la 3FN (P-01, P-02 y P-03), con el procedimiento de la sección «Plan de la base de
   datos» (BD.3).**
      - Rama nueva desde `main` (`52628d7`). Se lleva el código de `cambios-en-procesos`.
      - Se adaptan los usos de los modelos consolidados (tabla anterior) y los campos de firma pasan a `Contrato`.
      - Se borran las migraciones propias de la rama y se generan de nuevo sobre la base 3FN.
      - Se resuelven los 12 conflictos conservando lo de `main`.
      - D-46 a D-50 de la rama pasan a D-52 a D-56.
      - Se regenera `modelo_datos.md`; quedan 66 tablas propias: las 65 de la 3FN más `Tecnico`.
      - Batería completa, recorridos de navegador y `cargar_demo` desde cero.
2. **Correcciones de código:**
      - W-01: el representante legal firma con su CURP de `representante_curp`;
      - W-02: la segunda persona beneficiaria solo firma con sustitución aprobada;
      - W-03: la AC de prueba solo en desarrollo;
      - W-04: el texto del encabezado del registro, según el R-1 nuevo.
3. **Decisiones del cliente:**
      - R-1: faltantes con folio, aviso por correo y acuse solo con la documentación completa; incluye configurar el
          envío de correo;
      - M-06: actas siempre en los cinco programas;
      - B-07: quitar el vale después del pago;
      - registrar A-06, M-09, B-04 y N-05 en la bitácora.
4. **Cambio 1:** visita de campo con técnico del catálogo, exigida antes del dictamen técnico.
5. **Cambio 2:** revisión satelital preliminar antes de la verificación en campo.
6. **Historias y documentos:**
      - `modelo.json`, la propuesta y `CAMBIOS_HU.md` para HU-1.1 (R-1), HU-1.3 (visita) y, si se decide, HU-4.2;
      - el manual (3.1, 3.3, 5.3, 5.4 y 7.2), la guía de inicio, las guías de datos de prueba y la captura 01.
7. **Diseño (Paso 4):** diseño de persistencia, historias e interfaces y `modelo_datos.md`, ya sobre la base final.
8. **Pruebas de día:** batería completa y recorridos de navegador.

---

## Plan de la base de datos y de ejecución de los cambios

Cómo llevar lo nuevo de la rama, y lo que se decidió el 5-dic, a la base 3FN de `main` sin romper la aplicación ni
perder datos. Es un plan: no se ha ejecutado nada.

### BD.1 Principios

1. **Solo cambios aditivos.** Tablas nuevas (`CreateModel`) y campos nuevos (`AddField`) con valor por omisión o
      nulos. No se borra ni se renombra nada de la base 3FN. Así, las pantallas actuales siguen funcionando aunque los
      campos nuevos estén vacíos.

2. **Una migración por tema y por aplicación**, con nombre descriptivo, para poder revisarla, probarla y revertirla
      sola.

3. **Toda migración se prueba dos veces antes de llegar a `main`:**
      - sobre una base vacía (`docker compose down -v` y arranque);
      - sobre una copia restaurada de la base de `main` con la demostración cargada, que es la ruta de actualización.
4. **Respaldo antes de cada paso** que toque la base, y un plan de vuelta atrás probado.
5. **Nada de `reset --hard`, `push --force` ni reescribir historia** (regla 2 de `AGENTS.md`). Para revertir se usa
      `git revert` y se restaura el respaldo.

### BD.2 Esquema de llegada

**Punto de partida:** `main` en `52628d7`, con 65 tablas propias. Últimas migraciones por aplicación:

| Aplicación | Última migración en `main` |
| --- | --- |
| `nucleo` | `0015_consolidacion_c1_n1` |
| `recepcion` | `0003_observacion_validacion` |
| `dictamen` | `0006_consolidacion_c1_n1` |
| `contrato` | `0008_consolidacion_c1_n1` |
| `pagos` | `0006_consolidacion_c1_n1` |
| `portal` | `0001_cuentas_portal` |
| `ejecucion` | `0006_consolidacion_c1_n1` |
| `seguimiento` | `0006_consolidacion_c6` |

**Migraciones nuevas, en tres etapas.** Todas aditivas.

| Etapa | Aplicación | Migración propuesta (sigue a la de `main`) | Contenido | Riesgo con datos existentes |
| --- | --- | --- | --- | --- |
| 1 · Integración | `nucleo` | `0016_procesos_tecnico_firma_solicitud` | Tabla `Tecnico` (con su relación a `Programa` y su historial); `Usuario.rfc` y `Usuario.curp` (en blanco); `Expediente.datos_solicitud` (JSON, `{}` por omisión, también en su historial); en `Acuse`, los 8 campos de firma (en blanco o `False`) | Ninguno: los registros existentes quedan con valores vacíos y las pantallas los tratan como «sin firma electrónica» |
| 1 · Integración | `contrato` | `0009_contrato_firma_electronica` | En `Contrato`: `firma_tipo` (`autografa` por omisión), `firma_cadena_original`, `firma_sello`, `firma_certificado_serie` y `firma_certificado_pem` (en blanco), también en su historial | Ninguno: los contratos firmados quedan como firma autógrafa, que es lo que eran |
| 1 · Integración | `recepcion` | `0004_poligono_tecnico` | `Poligono.tecnico` (llave foránea opcional a `Tecnico`) | Ninguno |
| 1 · Integración | `ejecucion` | `0007_verificacion_tecnico` | `Verificacion.tecnico` (llave foránea opcional a `Tecnico`) | Ninguno |
| 2 · Cambio 1 | `recepcion` | `0005_visita_campo` | Tabla `VisitaCampo` con su historial (ver la propuesta, P.2) | Ninguno. Los expedientes que ya tienen dictamen no se ven afectados; la regla «visita antes del dictamen» solo aplica a los que aún no se dictaminan, y se activa por configuración |
| 3 · Cambio 2 | `ejecucion` | `0008_revision_satelital` | Tabla `RevisionSatelital` con su historial (ver la propuesta, P.3) | Ninguno; no cambia estados |

**Cambios que no tocan la base:**

| Tema | Dónde | Cómo se aplica |
| --- | --- | --- |
| R-1 (faltantes con folio y aviso por correo) | `recepcion/servicios.py`, `datos/flujo_tramite.json` y configuración de correo | Usa tablas que ya existen: `RevisionRequisito` con estado «faltante», `Notificacion` con medio «correo» y `Acuse` para el aviso y el acuse de recepción. Sin migración |
| M-06 (actas siempre) | `reglas/PS.json`, `reglas/RHF.json` y `datos/formularios_programas.json` | `cargar_reglas` actualiza los `Requisito` con `update_or_create`. Los expedientes ya registrados conservan sus revisiones; solo los nuevos piden las actas siempre |
| B-07 (sin vale después del pago) | `datos/flujo_tramite.json` y `contrato/planta.py` | Se carga con `cargar_catalogos`. Antes, revisar que no haya expedientes de demostración en «vale_entregado» que hayan llegado desde «pagada» |
| Catálogo de técnicos | `datos/tecnicos.json` | Lo carga `cargar_catalogos` (idempotente) |
| W-03 (AC de prueba solo en desarrollo) | `probosque/settings.py` y `docker-compose.yml` | Variable de entorno; sin base |
| Cambio 2 (rásters) | `docker-compose.yml` (volumen de solo lectura) | Sin base; los rásters no se copian (regla 10) |

**Resultado:** 66 tablas propias al terminar la etapa 1 (las 65 más `Tecnico`) y 68 al terminar las etapas 2 y 3 (más
`VisitaCampo` y `RevisionSatelital`).

### BD.3 Cómo ejecutar la etapa 1 (integración)

| Paso | Qué se hace | Cómo se comprueba |
| --- | --- | --- |
| 1 | Avisar en el tablero de `AGENTS.md` que se integra (archivos: `sistema/*/models`, `sistema/*/migrations`, los 12 en conflicto) y que nadie más toque modelos | Renglón «En curso» |
| 2 | **Respaldar** la base y los archivos del entorno donde se probará (ver abajo) | Los archivos del respaldo existen y no están vacíos |
| 3 | Crear la rama `integracion-procesos-3fn` desde `origin/main` (`52628d7`) | `git log -1` muestra `52628d7` |
| 4 | Fusionar `cambios-en-procesos` y resolver los 12 conflictos conservando lo de `main` (identidad visual, periodos de los programas en la ventanilla, avisos plegables, pruebas W-40, documentos W-41) | `git diff --check` limpio; la aplicación arranca |
| 5 | **Borrar las migraciones de la rama:** `nucleo 0013` a `0016`, `contrato 0006` a `0008`, `recepcion 0004` y `ejecucion 0005`. Se conservan las de `main` | `showmigrations` sin dos «hojas» en la misma aplicación |
| 6 | Llevar los cinco campos de firma de `FirmaContrato` a `Contrato` y adaptar el código de la rama a los modelos consolidados (tabla de la sección «Verificación de la base de datos»): `FirmaContrato` y `SinFirma` → `Contrato`; `ElementoFormalizacion` y `ComprobanteCuenta` → `Documento`; `Vivero` → `Unidad` con tipo vivero; `RevisionPropiedad` → `DictamenJuridico`; `Cheque` → `Pago` | `grep` de esos nombres sin resultados fuera de las migraciones de `main` |
| 7 | `makemigrations` y **revisar cada migración generada:** solo `CreateModel` y `AddField` (y `AlterField` de textos de ayuda, si los hay). Un `RemoveField`, `DeleteModel` o `RenameField` inesperado indica que un modelo se tomó de la rama y no de `main`: se corrige el modelo, no la migración | Lectura de los cuatro archivos; `makemigrations --check --dry-run` sin cambios |
| 8 | `migrate --plan` sobre una base vacía y luego `migrate`, `cargar_catalogos`, `cargar_reglas` y `cargar_demo` | Termina sin errores; la demostración se ve igual que en `main` |
| 9 | **Ruta de actualización:** restaurar el respaldo de la base de `main` (con datos) en un entorno aparte y aplicar `migrate` | Los conteos de expedientes, acuses, contratos firmados, pagos y documentos son iguales antes y después; los campos nuevos están vacíos |
| 10 | **Reversibilidad:** en ese mismo entorno, `migrate nucleo 0015`, `migrate contrato 0008`, `migrate recepcion 0003` y `migrate ejecucion 0006`, y luego `migrate` de nuevo | Se revierte y se vuelve a aplicar sin errores; los conteos no cambian |
| 11 | Renumerar D-46 a D-50 de la rama como D-52 a D-56 y agregar el renglón de la integración. Regenerar `modelo_datos.md` (66 tablas) | `grep` de D-46 a D-50 en `AVANCE.md`, `CAMBIOS_HU.md` y `AGENTS.md` solo muestra los de `main` |
| 12 | Batería completa y recorridos de navegador, **de día** | Todo en verde; una falla a ratos se repite sola antes de investigarla |
| 13 | Commits por tema (regla 3): integración y adaptación a la 3FN; migraciones regeneradas; documentación. Joshua autoriza la fusión a `main` y que `prototipos` quede igual que `main` | Mensaje en el tablero |

**Respaldo y vuelta atrás.** Desde `sistema/`, dentro de WSL. Usuario y base son los de `.env` (`BD_USUARIO` y `BD_NOMBRE`; por omisión, `probosque`):

```bash
# Respaldo de la base (formato propio de PostgreSQL) y de los archivos subidos
docker compose exec -T bd pg_dump -U probosque -d probosque -Fc > respaldo_antes_integracion.dump
docker compose run --rm --no-deps web tar -czf - -C /srv archivos > respaldo_archivos.tar.gz

# Vuelta atrás: código con git revert del commit de fusión y base restaurada
docker compose exec -T bd pg_restore -U probosque -d probosque --clean --if-exists < respaldo_antes_integracion.dump
```

- Los respaldos no se versionan: tienen datos y pesan (reglas 5 y 10).
- Se guardan fuera del repositorio.

### BD.4 Cómo ejecutar las etapas 2 y 3 (Cambio 1 y Cambio 2)

Cada una en su propia rama desde `main` ya integrado, con el mismo ciclo de la etapa 1: respaldo, modelo,
`makemigrations`, revisión de que solo haya `CreateModel` y `AddField`, base vacía, ruta de actualización,
reversibilidad, pruebas y commit.

Además, en cada etapa:

- **Cambio 1:** la regla «visita verificada antes del dictamen» se activa con `exigir_visita_verificada` en
    `formularios_programas.json`.
    - Primero se despliega apagada y se registran las visitas.
    - Luego se enciende.
    - Así ningún expediente ya validado queda trabado al actualizar.
- **Cambio 2:**
    - Se monta el volumen de solo lectura de los rásters y se agrega `CALCULADORA_RESULTADOS_DIR`.
    - Si los rásters no están, la tarjeta dice «Revisión satelital no disponible» y el resto de la verificación sigue
        igual.
    - Las pruebas usan rásters pequeños creados en la propia prueba.
- **R-1 (sin migración):**
    - Se configura el envío de correo por variables de entorno: en desarrollo los correos se escriben en la consola o
        en archivos, y en las pruebas en memoria.
    - Si el correo falla, el aviso queda generado y la pantalla pide entregarlo impreso; el registro no se pierde.

### BD.5 Qué deben hacer las personas del equipo

| Situación | Qué hacer |
| --- | --- |
| Ya usaban la rama `cambios-en-procesos` en su equipo | Su base tiene aplicadas migraciones que se borran (`nucleo 0013_acuse…`, etc.). Hay que recrearla: `docker compose down -v` y `docker compose up --build`, que carga la demostración del día. No sirve restaurar un respaldo de la rama sobre la base nueva |
| Trabajan en `main` | Al traer la integración, basta `docker compose up --build`: las migraciones nuevas se aplican solas al arrancar (`PREPARAR_SITIO=1`) y no tocan los datos |
| Quieren conservar datos propios de la rama | Exportarlos antes con `dumpdata` de los modelos que no cambian (`nucleo.Tecnico`, que de todos modos sale de `tecnicos.json`). Lo demás de la rama es de demostración y se vuelve a generar con `cargar_demo` y `datos_prueba_programas/` |

### BD.6 Lista de comprobación final

| Comprobación | Resultado esperado |
| --- | --- |
| `makemigrations --check --dry-run` | Sin cambios |
| `showmigrations` | Una sola cadena por aplicación; ninguna migración de la rama vieja |
| Conteos antes y después en la ruta de actualización | Iguales en expedientes, acuses, contratos, pagos, documentos, verificaciones y polígonos |
| Arranque limpio con demostración | Sin errores; los 6 programas muestran su periodo (D-47 de `main`) y el registro dinámico por programa |
| Firma electrónica | Acuse y contrato con la e.firma de prueba; verificación en `/acuses/verificar/` con la AC de prueba solo en desarrollo |
| Batería completa y 40 recorridos de navegador | En verde, de día |
| `modelo_datos.md`, diseño de persistencia e historias e interfaces | Regenerados sobre la base final |

---

## Requisitos de la rama: notas de revisión contra el estado actual

Esta rama es una **actualización de `main`** que atiende las notas de revisión del equipo. Las notas dicen:

- el acuse solo se da si se entregaron los archivos;
- la solicitud se llena junto con la revisión de documentos;
- hay que restituir al Tesorero;
- hay que seguir los formatos A y B;
- hay que mandar a imprimir el acuse;
- se pide firma electrónica;
- hay que limitar los archivos por programa;
- hay que marcar el municipio;
- hay que revisar el RFN en CC;
- hace falta un selector de técnicos;
- hay que validar los datos y los polígonos;
- hay que revisar los flujos;
- se pide una carpeta con datos de prueba por programa.

Esta tabla compara cada nota con lo que hay en la punta `5a692ef` de `integracion-procesos-3fn`.

| # | Nota de revisión | Estado actual | ¿Cumple? |
| --- | --- | --- | --- |
| R-1 | «Cuando se registra… de una vez pida los documentos, para que si le falta algo, no termine el proceso; **el acuse solo se da si se entregó los archivos**» | **Se cumple desde `cfa8dc5`.** Si falta un documento obligatorio, no hay alta, folio ni acuse. El choque con las ROP 8.1.1.2, fr. XIV (5 días para completar) quedó en la bitácora como decisión del cliente | Sí (decisión del cliente pendiente) |
| R-2 | «Llenar solicitud se fusiona con revisar documentos» | Registro y revisión documental en una sola pantalla; cada requisito se adjunta o se marca en el registro | Sí |
| R-3 | «Por qué quitamos la parte del tesorero»; en PEG, «meter a otras personas aparte del tesorero» | Presidente, Secretario y Tesorero obligatorios, con CURP, en los seis programas. PEG agrega Guardabosque, persona cobeneficiaria y Presidente del Consejo de Vigilancia | Sí |
| R-4 | «Seguir bien el formato de llenado de A y B» | Apartados I a IV del FO-PB-501-A y 501-B y FO-PB-502 completo, con declaratoria literal (secciones 3 y 4 y anexo A) | Sí |
| R-5 | «Mandar a imprimir el acuse generado» | Vista `/acuses/<folio>/imprimir/` con impresión directa | Sí |
| R-6 | «**Firma electrónica**» | **Se cumple.** e.firma X.509 local con RSA-SHA256 (`cfa8dc5`). Valida la autoridad emisora contra AC de confianza configurables y el uso de llave (V-01), coteja el RFC o la CURP del firmante (V-02) y explica en pantalla y en el manual que la e.firma es personal (V-03) (`7903d35`). Queda un error en el cotejo del representante legal (W-01) | Sí, con observaciones |
| R-7 | «Limitar qué archivos se suben en función del programa» | Extensiones por programa y requisito en `formularios_programas.json`, más medidas de la foto de PEG y validación de polígonos | Sí |
| R-8 | «Seguir el flujo de nuestro proyecto. Quiénes lo hacen» | Cada acción exige su unidad (Delegación, Dirección, Jurídica, Secretaría Técnica, Administración y Finanzas, Fiduciaria, vivero) y sigue `flujo_tramite.json` | Sí |
| R-9 | «Que se marque el municipio» | Contorno del municipio en los mapas de registro, ubicación y dictamen | Sí |
| R-10 | «Checar si RFN pertenece a Capturando» | CC, PS y PEG sin prestador con RFN; MFS, RHF y PSAHEM con prestador | Sí |
| R-11 | «Selector para los técnicos; verificar qué programas tienen» | Catálogo `Tecnico` (`datos/tecnicos.json`) por Delegación y programa, en polígono y verificación | Sí |
| R-12 | «Validar que lo que se haya metido coincida con los datos metidos» | CURP (formato, dígito, fecha, sexo y entidad), RFC, nombre contra el FO-PB-502, código postal, teléfonos, desgloses y rangos | Sí |
| R-13 | «Hay que validar los polígonos» | Geometría válida, dentro del municipio, rango de superficie y reglas de RHF y PS | Sí |
| R-14 | «Checar flujos en todo» | Revisado en las cuatro revisiones de esta auditoría; las 26 historias cumplen (sección 6) | Sí |
| R-15 | «Haz una carpeta con los datos de prueba de cada programa» | `datos_prueba_programas/` con documentos, polígonos válidos e inválidos, certificado y guía por programa | Sí, con detalles (Paso 6 del enfoque) |
| R-16 | «Hazlo dinámico… modificar un json» para nuevos programas | `datos/formularios_programas.json` y `reglas/<CLAVE>.json`, sin tocar código | Sí |

**Las 16 notas se cumplen.** Quedan observaciones menores en la firma electrónica (W-01 a W-03) y en un texto de la
pantalla de registro (W-04).

---

## Enfoque: lo que se debe hacer ahora

> **Desde el 5-dic, el orden vigente es el del «Plan de trabajo con las decisiones».** Los pasos de abajo
> conservan el detalle técnico de cada tema.

Revisión del proyecto completo, en el orden recomendado.

### Paso 0 · Cerrar los detalles de la firma electrónica y del registro (W-01 a W-04)

V-01, V-02 y V-03 están hechos (`7903d35`). Quedan cuatro detalles:

1. **W-01 (media).** En `contrato/firma.py`, `_identidades_firmantes_contrato` debe leer la CURP del representante
      desde `datos_solicitud["representante_curp"]` (y su RFC, si se captura), que es donde la guarda el registro
      (`recepcion/formularios_dinamicos.py:554`). Agregar la prueba `test_hu_3_3_…` en que el representante legal firma
      con su e.firma.

2. **W-02.** Quitar a la segunda persona beneficiaria de las identidades que pueden firmar el contrato, salvo que
      exista una sustitución aprobada por el Comité (HU-6.1, flujo de sustitución). Hoy puede firmar en lugar del
      titular sin trámite.

3. **W-03.**
      - No confiar en la AC de prueba por omisión: moverla a `datos_prueba_programas/firma_electronica/` y apuntar
          `EFIRMA_AC_DIR` a ella solo en el `docker-compose.yml` de desarrollo y pruebas.
      - O hacer que el sistema avise al arrancar con `DEBUG=False` si la AC de prueba está entre las de confianza.
      - Hoy la única protección es una nota en `datos/ac_confianza/README.md`.
4. **W-04.** Corregir el encabezado de `recepcion/templates/recepcion/registrar.html` (línea 14), que dice «marcar
      los pendientes como Faltante para complementar dentro del plazo de las ROP (5 días hábiles)», y volver a tomar la
      captura `01_registro_dinamico_documentos.png`.

### Paso 1 · Cerrar las decisiones con el cliente (Joshua)

- Llevar a PROBOSQUE las 7 decisiones (renglones 0-a y 2 a 7) en una sola consulta.
- La de R-1 es la más importante: el sistema hoy sigue la nota de revisión, con bloqueo, y no las ROP (5 días para
    completar). Si el cliente prefiere las ROP, el cambio es acotado: volver a permitir «Faltante» en el registro.

- Con las respuestas, ajustar solo datos (`reglas/*.json`, `datos/*.json`), salvo R-1, que toca
    `recepcion/servicios.py`.

### Paso 2 · Integrar la rama a `main` (lo autoriza Joshua)

`main` está en `52628d7`, con la base consolidada en 3FN. Pasos:

1. Crear una rama desde `main` actual y llevar los cambios de `cambios-en-procesos`.
2. Resolver los 12 archivos en conflicto: `AGENTS.md`, `MANUAL_DE_USUARIO.md`, `AVANCE.md`, `contrato/firma.py`,
      `contrato/models/__init__.py`, `contrato/models/firma.py`, `modelo_datos.md` y `.mmd`, `nucleo/catalogos.py`,
      `nucleo/views.py`, `pagos/vistas/solicitudes.py` y `recepcion/views.py`.

3. Borrar las migraciones propias de la rama y generarlas de nuevo, una por aplicación, sobre la base consolidada:
      `nucleo 0013` a `0016`, `contrato 0006` a `0008`, `recepcion 0004` y `ejecucion 0005`.

4. Revisar que los modelos nuevos (`Tecnico`, `Expediente.datos_solicitud`, campos de firma en `Acuse` y
      `FirmaContrato` con `certificado_pem`, y `tecnico` en `Poligono` y `Verificacion`) respeten la consolidación 3FN.

5. Renumerar D-46 a D-50 como D-51 a D-55 y corregir sus menciones en `AVANCE.md`, `CAMBIOS_HU.md`, `AGENTS.md`
      (mensaje M-2) y el código.

6. Regenerar `modelo_datos.md` y el diseño de persistencia (paso 4).
7. Correr de día la batería completa, los recorridos de navegador, `makemigrations --check` y `cargar_demo` desde
      cero.

8. Mantener `prototipos` igual que `main` al subir.

### Paso 3 · Manual de usuario: hecho

Texto al día (`61305f0`), procedimiento personal de la e.firma (V-03) y 6 capturas nuevas en
`documentacion/4_usuarios/capturas/` (`42688a5`). Solo hay que volver a tomar la captura 01 cuando se corrija W-04.

### Paso 4 · Regenerar los documentos de diseño

- **Diseño de persistencia** (`documentacion/2_diseno/persistencia/`): no incluye `Tecnico` ni los campos nuevos.
    Regenerarlo después de integrar: `extraer_persistencia.py` → `generar_diseno_persistencia.py --preparar` →
    `generar_diseno_persistencia.py`.

- **Historias e interfaces** (`documentacion/2_diseno/historias_e_interfaces/`): regenerarlo con las capturas del
    paso 3.

### Paso 5 · Estabilizar las pruebas

En la sexta revisión pasaron los 40 recorridos de navegador y 662 pruebas rápidas; 1 falló en paralelo y pasa sola
(sección 7). Las fallas a ratos en paralelo aparecieron en todas las corridas nocturnas. Hay que repetir de día y, si siguen, revisar las pruebas que crean acuses o firmas o dependen de la hora.
Esto es más importante ahora que cada acuse puede llevar una firma RSA.

### Paso 6 · Repositorio: hecho

Hecho en `61305f0`:

- `datos_prueba_programas/` está en el mapa de `AGENTS.md`;
- las guías citan 8.1.1.2, fr. XIV;
- el README de datos de prueba ya describe el par e.firma de prueba (`.cer` y `.key`);
- `sistema/README.md` lista los archivos de datos nuevos;
- el tablero tiene el mensaje M-2 para Joshua.

Solo queda commitear este informe junto con la integración, cuando lo pida Joshua.

### Paso 7 (opcional) · Video de la versión final

Los videos de los sprints son entregas y no cambian. Si se quiere mostrar la versión final, grabar uno aparte
después de los pasos 2 y 3.

### Paso 8 · Visita de campo, revisión satelital y verificaciones de terceros (propuesta)

Propuesta sin implementar, en la sección siguiente: archivo del terreno → asignación del técnico del catálogo → resultado de la visita (HU-1.3); revisión satelital preliminar con los rásters de la Calculadora antes de la verificación en campo (HU-4.2); y la tabla de procesos que verifican técnicos o terceros. Aprobarla con Joshua e implementarla después del Paso 2.

---

## Propuesta de cambios en los procesos: visita de campo, revisión satelital y verificaciones de terceros

> **Aprobada el 5-dic-2026:** Cambio 1, con la visita «Verificado» exigida antes del dictamen técnico, y Cambio 2,
> antes de la verificación en campo. **Todavía no hay nada implementado.** Describe qué cambiar, dónde y con qué fundamento, para
> decidirlo con Joshua y, si aplica, con el cliente. Conviene hacerla **después de integrar la rama a `main`**
> (Paso 2), para no sumar migraciones a los conflictos.
>
> **Criterio acordado:** el técnico **no tiene perfil ni usuario** en el sistema. Es un registro del catálogo
> `Tecnico` (`datos/tecnicos.json`). El personal de la Delegación que lo asigna, o el área que revisa, sube lo que
> el técnico levantó en campo y registra si se cumplió.

### P.1 Qué dicen las Reglas de Operación

| Tema | Qué dice | Dónde |
| --- | --- | --- |
| Archivo del terreno que entrega la persona | Plano, croquis o captura de Google Earth con al menos una coordenada de un vértice, firmado; en MFS, el polígono del estudio georreferenciado en shapefile | CC-REQ-13 (línea 4314), PSA-REQ-12 (línea 1634), MFS-REQ-17 (línea 7050). PS y RHF no lo piden (RHF trae el plano dentro del PTRFI, RHF-REQ-22 y 23) |
| Levantamiento en campo después de recibir el expediente | «Posteriormente se procederá al levantamiento en campo de la poligonal y recopilación de datos técnicos»: lo hacen las Delegaciones | PSAHEM (línea 2249), RHF (líneas 3518 y 3541), CC (líneas 4858 y 4871), PS (líneas 6168 y 6182), MFS (líneas 8065 y 8076) |
| Fecha y lugar de la visita | El comprobante del FO-PB-501-A trae «Lugar de reunión y fecha para visita técnica de campo» | Línea 12052 |
| Refrendos | «Solo se validarán con la visita en campo» y, en su caso, la actualización de la documentación legal | PSAHEM (línea 2254) y CC (línea 4860) |
| Dictamen técnico | Usa la información de la Delegación y el Sistema de Información Geográfica de PROBOSQUE, «verificada en campo» | Glosario, en `datos/dictamen.json` |
| Verificación de lo ejecutado | PSAHEM: visita de campo con minuta firmada por la persona beneficiaria, el técnico comisionado y, en su caso, el asesor técnico independiente. CC: Informe Final FO-PB-509-A firmado por la persona beneficiaria y el personal comisionado. PS y RHF: formato de verificación de conclusión en campo y sobrevivencia | PSAHEM 7.2 (líneas 1376 a 1380), CC 7.2 (líneas 4094 a 4100), PS 7.2 (líneas 5443 a 5449), RHF 10.1 n) y t) (líneas 3566 y 3592) |
| Imágenes de satélite | **No se mencionan.** La revisión satelital sería un apoyo de gabinete y nunca reemplazaría la visita | Supuesto configurable y duda para el cliente (regla 6 de `AGENTS.md`) |

### P.2 Cambio 1 · Archivo del terreno → asignación del técnico → resultado de la visita (HU-1.3)

**Flujo propuesto**, todo lo registra el personal de la Delegación; no hay perfil de técnico:

1. **Archivo del terreno (en el registro, HU-1.1).**
      - Es el requisito de croquis, plano o polígono del programa: CC-REQ-13, PSA-REQ-12 o MFS-REQ-17.
      - Se declara por programa en `datos/formularios_programas.json` (`requisitos_terreno`).
      - En PS y RHF, donde las ROP no lo piden, se propone pedir un punto o croquis de referencia, como supuesto
          configurable y duda para el cliente.
      - Si el archivo es geográfico (GeoJSON, KML o shapefile), el mapa lo dibuja como capa «Terreno declarado»,
          distinta del polígono levantado; si es PDF o imagen, se enlaza.

2. **Asignación del técnico (pestaña Ubicación).**
      - Solo se habilita si ya existe el archivo del terreno.
      - Se elige del catálogo `Tecnico`: personal de la Delegación del expediente y del programa. Los prestadores con
          RFN solo en MFS, RHF y PSAHEM, como hoy.
      - Se registran la fecha y el lugar de reunión (dato del comprobante del FO-PB-501-A).
      - Se puede reasignar con motivo; queda en el historial.
      - Panel «Visitas por realizar» en la bandeja de la Delegación.
3. **Resultado de la visita (lo sube quien asignó o quien revisa).** Se registra:
      - la fecha real;
      - el polígono que levantó el técnico, en archivo o dibujado (reutiliza `registrar_poligono`, que hoy ya valida
          geometría, municipio y reglas de RHF y PS);
      - la minuta o el formato de campo;
      - el resultado, que puede ser:
          - **«Verificado: coincide con el terreno declarado»**;
          - **«Verificado con diferencias»**: el sistema calcula el traslape y la diferencia de superficie contra el
              terreno declarado;
          - **«No verificado»**, con motivo (sin acceso, conflicto, persona ausente).
      - El polígono queda ligado a la visita y al técnico asignado.
4. **Reglas nuevas (configurables por programa; PEG no aplica porque no usa polígono).**
      - El polígono «levantado en campo» solo se registra con una visita asignada.
      - El envío a la Dirección (HU-1.2) o el dictamen técnico (HU-2.1) piden una visita «Verificado». Hay que decidir
          en qué momento, porque las ROP ponen el levantamiento «posteriormente» a la recepción.
      - En refrendos, la visita verificada es la validación que piden las ROP.
5. **Dictamen técnico (HU-2.1).**
      - El análisis cartográfico muestra el terreno declarado contra el polígono levantado (traslape y diferencia de
          superficie), el técnico y el resultado de la visita.
      - Un resultado «No verificado» o «con diferencias» mayores a un umbral configurable pone automáticamente «no
          cumple» o exige justificación.

**Dónde cambiaría:**

| Archivo | Cambio |
| --- | --- |
| `recepcion/models.py` | Modelo nuevo `VisitaCampo`, con historial: expediente, archivo del terreno (documento), técnico (`Tecnico`), asignada por y en, fecha programada, lugar de reunión, estado (asignada, realizada, no realizada), fecha realizada, polígono levantado, resultado, traslape y diferencia contra lo declarado, minuta y observaciones. Migración de `recepcion` |
| `recepcion/servicios.py` | `asignar_tecnico`, `reasignar_tecnico` y `registrar_resultado_visita` (llama a `registrar_poligono`), con `@registra_usuario` y eventos en la bitácora del expediente |
| `recepcion/forms.py`, `views.py`, `urls.py`, `templates/recepcion/pestanas/ubicacion.html` | Tarjetas «Archivo del terreno», «Asignar técnico» y «Resultado de la visita»; el formulario actual de polígono pasa a ser parte del resultado |
| `estaticos/js/mapa_poligono.js` | Capa «Terreno declarado» |
| `dictamen/tecnico.py` | Datos de la visita en `analisis_cartografico` y su regla en la lista de verificación |
| `nucleo/models.py` (`bandeja`) | Panel «Visitas por realizar» |
| `datos/formularios_programas.json` | `requisitos_terreno`, `exigir_visita_verificada` (`antes_de_envio` o `antes_de_dictamen`) y umbral de diferencia |
| `pruebas/` | `test_hu_1_3_…`: no se asigna sin archivo del terreno; solo técnicos de la Delegación y del programa; el polígono queda ligado a la visita; el resultado con diferencias calcula el traslape; en refrendo se exige la visita; trazabilidad |
| Manual 3.3, `CAMBIOS_HU.md` y bitácora | HU-1.3 gana un criterio («Existe el técnico asignado y el resultado de la visita»): por la regla 7 va en `modelo.json` y en la propuesta |

### P.3 Cambio 2 · Revisión satelital preliminar antes de la verificación en campo (HU-4.2)

**Programas:** los que pagan por superficie verificada en campo: **CC, PS, RHF y PSAHEM**. No aplica a MFS, cuya
verificación es un entregable de gabinete, ni a PEG, que se verifica con reportes mensuales.

**Fuente de los datos, sin conexión y sin copiar archivos:**

- Los rásters de la Calculadora del propio proyecto (`calculadora/resultados/`): Sentinel-2 L2A a 10 m, EPSG:32614,
    la misma rejilla de 21,215 × 21,211 px para todo el Estado.
    - `edomex_serie_2023_2025/bosque_por_anio.tif`: un bit por año, 2023 a 2025.
    - `cambio_2024_2025.tif` y `edomex_2025_2026_sepoct/cambio_2025_2026.tif`: 0 sin bosque, 1 estable, 2 pérdida
        por incendio, 3 otra pérdida, 4 ganancia.
    - `anio_perdida.tif`.
- Se montan de solo lectura en los contenedores (un volumen en `docker-compose.yml` y la variable
    `CALCULADORA_RESULTADOS_DIR`), sin duplicarlos (regla 10).

- Se leen con el GDAL que ya trae GeoDjango. La imagen no tiene numpy, así que se lee por renglones solo dentro del
    polígono, con líneas de barrido: es rápido para polígonos de predio.

**Qué mide, dentro del polígono vigente:**

- superficie y porcentaje con cobertura arbórea en 2023, 2024 y 2025;
- hectáreas estables, de ganancia, de pérdida por incendio y de otra pérdida en cada periodo;
- el año de la última pérdida.

**Resultado preliminar.** Nunca es final, no cambia el estado ni autoriza un pago. Puede ser:

- **«Probable cumplimiento, requiere confirmación en campo»**;
- **«Posible incumplimiento, requiere confirmación en campo»**;
- **«No concluyente, requiere verificación en campo»**.

Las reglas van en `datos/ejecucion.json` → `revision_satelital`, marcadas como supuesto:

| Programa | Regla propuesta (supuesto configurable) |
| --- | --- |
| PSAHEM | Conservar la cobertura. Probable cumplimiento si la pérdida en el periodo es menor a un umbral (por ejemplo, 5 % del polígono) y la cobertura sigue arriba del mínimo de la categoría (50 % en bosque templado, 40 % en tropical caducifolio y semiárido, `reglas/PSA.json`). Si no, posible incumplimiento |
| CC | Plantaciones y reforestaciones de 4 o más años. Probable cumplimiento si hay cobertura y no hay pérdida significativa; posible incumplimiento si hay desmonte o incendio dentro del polígono |
| RHF y PS (planta nueva) | Sentinel-2 a 10 m y con umbral NDVI 0.51 **no detecta planta joven**: el resultado normal es «No concluyente». Sí alerta pérdidas dentro del polígono (incendio, desmonte, cambio de uso). En preservación de reforestaciones de hasta 3 años y en mantenimiento de plantaciones, la estabilidad o la ganancia pueden dar «Probable cumplimiento» |

**Quién y cuándo.**

- Lo registra la Delegación del expediente o el área responsable (Dirección), sin perfiles nuevos.
- Se necesita un polígono vigente y el expediente en ejecución, antes de la visita de verificación.
- Se puede repetir; cada revisión guarda el usuario, la fecha, la corrida usada y las cifras (historial).

**Confirmación en campo.**

- Al registrar la verificación (HU-4.2), con la minuta, el formato o el informe firmado como hoy, el sistema liga la
    última revisión satelital y anota si el campo la confirmó o la contradijo.

- Solo la verificación de campo cuenta para el pago y el ajuste, como dicen las ROP.
- Opcional: ordenar las visitas pendientes dejando primero las de «Posible incumplimiento».

**Limitaciones que deben verse en la pantalla y en el manual:**

- la máscara de zona forestal de la Serie VII del INEGI: lo que está fuera no se mide;
- el umbral NDVI es provisional (la Calculadora es un prototipo);
- los compuestos son de noviembre y diciembre, y el de 2026 es de septiembre y octubre;
- con 10 m de resolución, un polígono menor a unas 0.5 ha es poco confiable;
- solo hay datos de 2023 a 2026 y solo del Estado de México;
- las corridas nuevas de la Calculadora se agregan en `revision_satelital` sin tocar código.

**Dónde cambiaría:**

| Archivo | Cambio |
| --- | --- |
| `ejecucion/models/` | Modelo nuevo `RevisionSatelital`, con historial: expediente, polígono, corridas usadas, cifras en JSON, resultado preliminar, motivo, registrada por y en, y confirmación en campo (verificación ligada, coincide o difiere). Migración de `ejecucion` |
| `ejecucion/satelital.py` (nuevo) | Lectura de los rásters por renglones dentro del polígono y reglas por programa |
| `ejecucion/verificacion.py` | Ligar la revisión al registrar la verificación y calcular la confirmación |
| `ejecucion/templates/ejecucion/verificacion/_pestana.html` | Tarjeta «Revisión satelital preliminar» con el botón, las cifras, el resultado y las limitaciones |
| `probosque/settings.py`, `docker-compose.yml` | `CALCULADORA_RESULTADOS_DIR` y el volumen de solo lectura en los servicios del sistema y de pruebas |
| `datos/ejecucion.json` | Bloque `revision_satelital`: corridas, años, umbrales por programa y su nota de supuesto |
| `pruebas/` | `test_hu_4_2_…` con **rásters sintéticos pequeños** creados en la prueba con `GDALRaster`, sin depender de los reales: probable cumplimiento, posible incumplimiento, no concluyente, sin datos, confirmación al verificar, que no cambia el estado y trazabilidad |
| Manual 7.2, bitácora y `CAMBIOS_HU.md` | Nuevo renglón «Por decidir»: el uso del satélite no está en las ROP. HU-4.2 puede quedar sin criterio nuevo (es un apoyo) o ganar uno; si gana uno, va en `modelo.json` y la propuesta |

**Extensión opcional:** la misma revisión antes del dictamen (HU-2.1), para la elegibilidad por cobertura: PSAHEM al
menos 50 % o 40 %; RHF como máximo 49 %; CC con densidad mínima. Siempre como apoyo a la visita.

### P.4 Procesos que necesitan verificación de técnicos o de terceros

| Programa | Proceso | Quién verifica, según las ROP | ¿Lo registra hoy el sistema? | Propuesta |
| --- | --- | --- | --- | --- |
| CC, PS, RHF, PSAHEM, MFS | Levantamiento de la poligonal y datos técnicos después de recibir | Técnicos de la Delegación (prestador con RFN en MFS, RHF y PSAHEM) | Parcial: el polígono y el técnico, sin asignación ni resultado de la visita | Cambio 1 |
| CC, PSAHEM y refrendos de RHF y PS | Validación del refrendo «solo con la visita en campo» | Delegación | No | Cambio 1: visita verificada obligatoria en refrendo |
| Todos | Dictamen técnico con el SIG de PROBOSQUE y «verificado en campo» | Área responsable | Sí (análisis cartográfico) | Mostrar visita, terreno declarado y, opcionalmente, la revisión satelital |
| PSAHEM | Segunda ministración con minuta de verificación | Firmada por la persona beneficiaria, el **técnico comisionado** y, en su caso, el **asesor técnico independiente** (tercero) | Parcial: la minuta como archivo y el técnico de la Delegación (`Verificacion.tecnico`); no se registran el asesor ni las firmas | Registrar a los firmantes de la minuta: técnico del catálogo y asesor (prestador con RFN o registro CONAFOR). Revisión satelital previa (Cambio 2) |
| CC | Segunda ministración con el Informe Final FO-PB-509-A | Persona beneficiaria y **personal comisionado** | Sí, el documento; el comisionado solo como técnico de la verificación | Igual que PSAHEM; revisión satelital previa |
| CC | Inventario de carbono (objetivo 4.2 c) | PROBOSQUE | No | Fuera de las historias; registrarlo como necesidad futura |
| PS | Verificación de conclusión y sobrevivencia (mínimo 50 % en mantenimiento) | Delegación | Sí (superficie, sobrevivencia y técnico) | Revisión satelital previa, sobre todo para alertar pérdidas |
| RHF | Verificación de conclusión y sobrevivencia (70 % templada, 40 % cálida); diagnóstico técnico; PTRFI elaborado por un **prestador con RFN** (tercero) | Delegación y prestador | Sí la verificación; el prestador del PTRFI solo como dato de la solicitud | Ligar el prestador del PTRFI al catálogo; revisión satelital previa |
| PS y RHF | Validación del Vale de Planta y salida de planta | **Vivero** | Sí (HU-3.4) | — |
| MFS | Estudio técnico por un **prestador con RFN**; autorización del PMF por **SEMARNAT**; certificación por la **entidad certificadora FSC** | Terceros; la Dirección revisa el entregable | Sí (revisión del entregable); no se registra quién lo emite ni su folio | Registrar emisor (SEMARNAT o certificadora), folio y fecha del oficio o certificado |
| PEG | Reportes mensuales del Guardabosque; evaluación del área; validación del **CASPEG** | Área responsable y CASPEG | Sí (HU-4.3) | — |
| PSAHEM | Emisión y entrega de cheques | **Fiduciaria** (tercero) | Sí (HU-5.3) | — |
| PSAHEM | Fondos concurrentes con la **CONAFOR** | Convenio con tercero | Parcial: año y superficie del convenio y PSA-REQ-19 | Cotejo de la superficie del convenio contra el polígono |
| Todos | Documentos emitidos por terceros: actas del **RAN**, poderes de **notario**, constancia de la **FGJEM**, certificado médico, estado de cuenta **bancario**, e.firma del **SAT** | Unidad Jurídica y Delegación | Solo formato y vigencia; la e.firma, ver V-01 | Cotejo manual de la Unidad Jurídica con folio del emisor. Para la e.firma, AC de confianza (V-01) |

### P.5 Orden sugerido

1. Aprobar la propuesta con Joshua. El uso del satélite y el momento de la visita obligatoria son decisiones del
      cliente.

2. Implementarla **después de integrar a `main`** (Paso 2 del enfoque). Primero el Cambio 1, que es la base porque
      da el polígono verificado; después el Cambio 2.

3. Actualizar `modelo.json` y la propuesta si las historias ganan criterios (regla 7), el manual (secciones 3.3 y
      7.2) y la bitácora (siguiente número libre después de integrar).

---

## 1. Resumen de la tercera revisión

Se revisaron contra el código los 3 commits que corrigen los hallazgos de la segunda revisión (N-01 a N-06 y P-04).

| Resultado | Hallazgos |
| --- | --- |
| **Corregidos en esta revisión** | N-01, N-02, N-03, N-04, N-05 y N-06 de la segunda revisión; con ellos quedan completos A-06 (salvo la e.firma real, por decidir), M-14 y M-16 de la primera. También P-04 |
| **Siguen por decidir con el cliente** | M-06, A-06 (e.firma real del SAT), M-09, B-04, B-07 y el alcance del cotejo jurídico (N-05) |
| **Siguen pendientes (integración, decide Joshua)** | P-01, P-02/N-07 y P-03/N-07. **P-03 empeoró**: ahora chocan cuatro migraciones (T-02) |
| **Nuevos** | T-01 (baja), T-02 y T-03 (forma de trabajo); ver sección 5 |

Lo más importante:

1. **Ya no queda ningún hallazgo de código de severidad alta o media.** El dictamen de PSAHEM rechaza puntos fuera
      de la tabla. El contrato y los acuses dicen «Sello de integridad del sistema (no es e.firma)». El quórum,
      los asistentes y la votación son obligatorios. El código de verificación sale en el PDF. El cotejo jurídico da
      prioridad a la CURP. Los límites de polígonos de PS salen de `reglas/PS.json`. Cada corrección tiene su prueba
      `test_hu_x_y_…`.
2. **La integración se complicó.** Las correcciones agregaron `nucleo 0014` y `contrato 0007`, números que ya usan
      las migraciones de consolidación de `prototipos`. Ahora chocan 4 migraciones y hay 10 archivos en conflicto, tanto
      con `prototipos` como con `main`, que ya avanzó.
3. **Pruebas:** no hay migraciones pendientes. En paralelo pasan 656 y fallan 6, pero las 6 pasan solas; son
   fallas a ratos, distintas en cada corrida. Las 6 pruebas nuevas pasan.

---

## 2. Sección a corregir

Esta sección junta **todo lo que sigue pendiente** al cierre de la tercera revisión (4 de diciembre de 2026) y lo
que se corrigió en ella, para mantener la trazabilidad. Marque la columna «Hecho» al corregir cada renglón. Las
rutas son relativas a la carpeta `sistema/`.

### 2.1 Para corregir en el código

| # | ID | Severidad | Qué corregir | Dónde | Cómo corregirlo | Hecho |
| --- | --- | --- | --- | --- | --- | --- |
| 0-a | R-1 | Alta | El registro terminaba y daba acuse aunque faltaran documentos | `recepcion/servicios.py` | Corregido en `cfa8dc5`: sin todos los obligatorios no hay alta ni acuse. Queda por decidir el choque con las ROP (renglón 0-a de «Lo que falta») | [x] |
| 0-b | R-6 | Alta | No había firma electrónica | `nucleo/firma_electronica.py` | Corregido en `cfa8dc5`: e.firma X.509 con RSA-SHA256 (ver 0-c y 0-d) | [x] |
| 0-c | V-01 | Media | No se validaba la autoridad que emitió el certificado | `nucleo/firma_electronica.py` | Corregido en `7903d35`: AC de confianza en `EFIRMA_AC_DIR`, `verify_directly_issued_by`, uso de llave y emisor visible (ver W-03) | [x] |
| 0-d | V-02 | Media | No se cotejaba al firmante | `contrato/firma.py`, `nucleo/acuses.py` | Corregido en `7903d35`: RFC y CURP en `Usuario` y cotejo obligatorio en acuses y contratos (ver W-01 y W-02) | [x] |
| 0-e | V-03 | Baja | El procedimiento personal de la e.firma no estaba escrito | `firmar.html`, manual 5.3 | Corregido en `7903d35` y `42688a5` | [x] |
| 0-f | W-01 | Media | El representante legal no puede firmar el contrato con su e.firma: se busca la clave `representante_legal` y el registro guarda `representante_curp` | `contrato/firma.py:162` | Leer `representante_curp` (y el RFC si se captura); prueba con el representante firmando | [x] |
| 0-g | W-02 | Baja | **Decidido 5-dic: solo con sustitución aprobada.** La segunda persona beneficiaria puede firmar el contrato del titular sin sustitución aprobada | `contrato/firma.py:165-167` | Solo con sustitución aprobada por el Comité (HU-6.1)  | [x] |
| 0-h | W-03 | Baja | **Decidido 5-dic: AC de prueba solo en desarrollo y pruebas.** La AC de prueba se acepta por omisión en `sistema/datos/ac_confianza/` | `probosque/settings.py` (`EFIRMA_AC_DIR`), `datos/ac_confianza/` | Moverla a los datos de prueba y configurarla solo en desarrollo y pruebas, o avisar con `DEBUG=False` | [x] |
| 0-i | W-04 | Baja | **Con el R-1 decidido el 5-dic, el texto debe decir: se registra con faltantes, se avisa por correo y el acuse se da solo con todo completo.** El encabezado del registro todavía ofrece marcar «Faltante» con 5 días | `registrar.html:14` (recepción); captura 01 del manual | Corregir el texto y volver a tomar la captura | [x] |
| 0-j | X-01 | Media | Correo del aviso de faltantes enviado dentro de la transacción del registro | `recepcion/servicios.py:428` y `:580` | Corregido en `27abf1c` | [x] |
| 0-k | X-02 | Baja | Falta el criterio de R-1 en HU-1.1 (`modelo.json`) | `sistema/especificacion/modelo.json` | Corregido en `27abf1c` | [x] |
| 0-l | X-03 | Baja | El `docker-compose.yml` confía en la AC de prueba por omisión; AC repetida en los datos de prueba | `docker-compose.yml`, `datos_prueba_programas/firma_electronica/` | Corregido en `27abf1c` | [x] |
| 0-m | X-04 | Obs. | Regla de visita encendida desde el inicio | `datos/formularios_programas.json` | Corregido en `27abf1c` | [x] |
| 0-n | Pruebas | Baja | El recorrido del sprint 2 con MFS falla en paralelo y pasa solo | `pruebas/test_sprint_2_recorrido_completo.py` | Pasa en las corridas de día de M-7 y de la octava revisión | [x] |
| 0-o | BD | Baja | No se repitió la actualización y reversibilidad sobre la copia de la base 3FN | Migraciones de la rama | Hecho según D-62 y M-7 (no repetido en la octava revisión) | [x] |
| 0-p | Y-01 | Baja | El aviso de la AC de prueba sale también en la demostración y en las pruebas | `nucleo/apps.py`, `docker-compose.yml` | Corregido en `acceab0` (queda Z-01) | [x] |
| 0-q | Y-02 | Baja | La función de `on_commit` no usa `robust=True` | `recepcion/servicios.py:624` | Corregido en `acceab0` | [x] |
| 0-r | Y-03 | Obs. | Se cayó el proceso en paralelo de `test_nucleo_volumen.py`; sola pasa | `pruebas/test_nucleo_volumen.py` | Pasó en la batería de la novena revisión | [x] |
| 0-s | Z-01 | Baja | `.env.ejemplo` trae `EFIRMA_PERMITIR_AC_PRUEBA=0` con `CARGAR_DEMO=1`: copiarlo vuelve a encender el aviso en la demostración | `sistema/.env.ejemplo` | Corregido en `d87ae6a` | [x] |
| 0-t | Z-02 | Media | Al cambiar de programa en el registro, el mapa pierde las clases de Leaflet y sus capas se van hacia arriba de la página | `estaticos/js/mapa_registro.js:105` | Corregido en `d87ae6a` (con su recorrido de navegador) | [x] |
| 0-u | C-3 | Pregunta | Las sociedades no capturan Presidente(a), Secretario(a) y Tesorero(a) del apartado I.3; el sistema solo los pide a núcleos agrarios | Formulario de registro | Supuesto anotado (R-21, `d87ae6a`); falta la respuesta de PROBOSQUE | [ ] |
| 0-v | C-4 | Pruebas | Falta la prueba manual con las guías `FLUJO_PRUEBA.md` de los seis programas | `datos_prueba_programas/<programa>/` | Recorrerlas después de C-1 | [ ] |
| 0-w | Z-03 | Baja | `test_nucleo_volumen.py` vuelve a caerse en la corrida en paralelo (dos de tres corridas); sola pasa | `docker/pruebas.sh` | Correrla aparte de la corrida con `-n`, sin tocar el código del sistema | [ ] |
| 0-x | Z-04 | Baja | HU-2.1 sin prueba de trazabilidad (el código sí guarda el historial) | `pruebas/test_hu_2_1.py` | Agregar `test_hu_2_1_trazabilidad` | [ ] |
| 0-y | Z-05 | Baja | La unión de HU-1.1 y HU-1.2 no está en el texto de las historias; la nota del 4-dic de `CAMBIOS_HU.md` quedó vieja | `modelo.json`, `CAMBIOS_HU.md`, propuesta | Actualizar las historias si Joshua lo aprueba (regla 7) | [ ] |
| 1 | T-01 | Baja | El aviso de homónimo del cotejo jurídico se resolvía buscando palabras en el motivo (HU-2.2) | `dictamen/juridico.py` | Corregido en `7f4d729`: casilla «Descarto la homonimia» y justificación por coincidencia, guardadas en el dictamen | [x] |
| — | N-01 | Media | Puntos de PSAHEM sin tope | `dictamen/tecnico.py` (`validar_puntos_criterio`) | Corregido en `a2faf75` | [x] |
| — | N-02 | Media | El contrato decía «Firma electrónica (e.firma)» | `contrato/models/firma.py`, `contrato/firma.py` | Corregido en `ce5ba89` | [x] |
| — | N-03 | Baja | Quórum premarcado | `dictamen/formularios/aprobacion.py`, `dictamen/aprobacion.py` | Corregido en `a2faf75` | [x] |
| — | N-04 | Baja | Código de verificación ausente en el PDF | `nucleo/firma_electronica.py`, `acuse_pdf.html` | Corregido en `ce5ba89` | [x] |
| — | N-05 | Baja | Bloqueo por homónimos | `dictamen/juridico.py` | Corregido en `a2faf75` (ver T-01) | [x] |
| — | N-06 | Baja | Límites de PS en el código | `recepcion/geometria.py`, `reglas/PS.json` | Corregido en `a2faf75` | [x] |

### 2.2 Decisiones del cliente (decididas el 5-dic-2026; confirmar con PROBOSQUE)

| # | ID | Qué decidir | Situación actual en el sistema | Hecho |
| --- | --- | --- | --- | --- |
| 2 | M-06 | ¿Las actas de elección y de incorporación del núcleo agrario se piden siempre (anexo FO-PB-501-A, IV.5 y IV.6) o solo con representante legal (cuerpo de las ROP de PS, VIII)? | **Decidido 5-dic: siempre, en los cinco programas (por implementar, plan 3).** CC y PSAHEM las piden siempre (CC-REQ-15, PSA-REQ-13); PS y RHF solo con representante (PS-REQ-15 a 18, RHF-REQ-15). Hay que aplicar un solo criterio en los cinco programas | [x] |
| 3 | A-06 | ¿Se integra una e.firma real del SAT? | **Decidido 5-dic: opcional, como hoy; revocación ante el SAT fuera de alcance.** Hoy es un sello de integridad del servidor, con la leyenda «no es e.firma» en acuses y contratos | [x] |
| 4 | M-09 | ¿Qué formato oficial de solicitud usa PEG? | **Decidido 5-dic: se mantiene el supuesto «SOLICITUD-PEG».** «SOLICITUD-PEG» con una declaratoria redactada como supuesto | [x] |
| 5 | B-04 | ¿MFS-REQ-17 acepta solo shapefile o también GeoJSON y KML? | **Decidido 5-dic: shapefile, GeoJSON y KML.** Acepta los tres como supuesto configurable | [x] |
| 6 | B-07 | ¿En PS y RHF se entrega el Vale de Planta después de pagar la primera ministración? | **Decidido 5-dic: se quita la entrega después del pago (por implementar, plan 3).** Existe la transición `pagada → vale_entregado`, marcada como supuesto | [x] |
| 7 | N-05 | ¿El cotejo con el Listado de Incumplidas alcanza a representantes, comisariado y segunda persona beneficiaria, o solo a las personas beneficiarias (8.1.1.1, fr. I y II)? | **Decidido 5-dic: todos, como hoy.** Se coteja a todos; la coincidencia por persona o CURP bloquea, y la de solo nombre es aviso | [x] |

### 2.3 Integración de la rama y forma de trabajo (decide Joshua)

| # | ID | Qué corregir | Cómo corregirlo | Hecho |
| --- | --- | --- | --- | --- |
| 8 | P-01 | **Decidido 5-dic: integrar sobre la base 3FN agregando de forma limpia lo de la rama (verificado que no está sobre la 3FN).** El trabajo está en `cambios-en-procesos` y no en `main` (regla 1 de `AGENTS.md`) | Que Joshua decida cuándo y cómo se integra | [x] |
| 9 | P-02 / N-07 | **Decidido 5-dic: D-52 a D-56.** **D-46 a D-50** de la bitácora se repiten con otras decisiones de `main` (D-51 está libre) | Renumerar al integrar (D-52 a D-56) y corregir los mensajes M-2 y M-3 del tablero | [x] |
| 10 | P-03 / T-02 / V-04 | **Decidido 5-dic: regenerar.** **12 archivos en conflicto** con `main` (`AGENTS.md`, `MANUAL_DE_USUARIO.md`, `AVANCE.md`, `contrato/firma.py`, `contrato/models/__init__.py`, `contrato/models/firma.py`, `modelo_datos.md` y `.mmd`, `nucleo/catalogos.py`, `nucleo/views.py`, `pagos/vistas/solicitudes.py` y `recepcion/views.py`) y **7 migraciones repetidas**: `nucleo 0013`, `0014` y `0015`, `contrato 0006`, `0007` y `0008`, y `ejecucion 0005` | Rehacer la rama sobre `main` actual y regenerar las migraciones sobre la base consolidada (Paso 2) | [x] |
| 11 | T-03 | El renglón D-47 de la bitácora se reescribió en lugar de agregar uno por ronda | Corregido en `7f4d729`: tres renglones, D-47 a D-49, uno por ronda (pero ver el renglón 9) | [x] |
| 13 | Paso 4 | **Decidido 5-dic: después de integrar.** Diseño de persistencia, historias e interfaces y capturas del manual sin regenerar | Regenerarlos después de integrar (Pasos 3 y 4) | [x] |
| — | P-04 | `CAMBIOS_HU.md` sin confirmar que los criterios no cambian | Corregido en `115fd32` | [x] |

### 2.4 Pruebas

| # | Qué corregir | Cómo corregirlo | Hecho |
| --- | --- | --- | --- |
| 12 | Al correr en paralelo fallan pruebas que pasan solas (3 en la primera revisión, 7 en la segunda y 6 en la tercera; ver la sección 7) | Repetir la batería completa de día. Si siguen las fallas, investigar si las pruebas comparten estado o dependen del reloj. No cambiar el código del sistema solo para que pasen (sección 7 de `AGENTS.md`) | [ ] |

---

## 3. Estado de los hallazgos de la primera revisión

### 3.1 Severidad alta

| ID | Hallazgo | Estado | Cómo quedó (verificado en el código) |
| --- | --- | --- | --- |
| A-01 | El registro rechazaba la solicitud con documentos faltantes | **Revertido** en `cfa8dc5` a petición de la nota de revisión R-1 | El registro se bloquea sin todos los documentos obligatorios. El choque con las ROP 8.1.1.2, fr. XIV queda como decisión del cliente (renglón 0-a de «Lo que falta») |
| A-02 | Segunda persona beneficiaria en núcleos agrarios | **Corregido** | Obligatoria en CC, PS, RHF, MFS y PSAHEM. En núcleo agrario debe coincidir con el Presidente, Secretario o Tesorero (o un suplente, en MFS); hay selector de cargo (`formularios_dinamicos.py:643-670`) |
| A-03 | Texto de la declaratoria | **Corregido** | `declaratorias_oficiales` con el texto literal de FO-PB-501-A v15 y FO-PB-501-B v6. Se guardan el texto aceptado y su versión en `datos_solicitud`. La de PEG queda marcada como supuesto (no hay anexo) |
| A-04 | PSAHEM con FSC: monto y superficie máxima | **Corregido** | `nucleo/reglas.condiciones()` activa `certificacion_FSC` si el predio declara FSC y PSA-REQ-17 está entregado. Se aplica en el registro, el dictamen y los montos. Prueba: 420 ha × $3,600 = $1,512,000 |
| A-05 | Puntaje de PSAHEM y PEG | **Corregido, con un hallazgo nuevo** | `dictamen/tecnico.calcular_puntaje` y `aprobacion.clave_orden` ordenan por mayor puntaje y luego por fecha. Pero los puntos de PSAHEM no se acotan (N-01) |
| A-06 | La «firma electrónica» no era e.firma | **Corregido** (`cfa8dc5`) | e.firma X.509 real con RSA-SHA256. Quedan V-01 (emisor de confianza) y V-02 (cotejo del firmante) |

### 3.2 Severidad media

| ID | Hallazgo | Estado | Cómo quedó |
| --- | --- | --- | --- |
| M-01 | FO-PB-502 incompleto | **Corregido** | 22 campos obligatorios y casilla «No tiene» para segundo apellido, teléfono fijo, red social y número interior; se agrega el correo |
| M-02 | Validación cruzada | **Corregido** | Dígito verificador de la CURP, entidad de nacimiento contra la CURP, nombre contra el FO-PB-502, código postal del Estado de México, teléfonos de 10 dígitos y CURP de la cobeneficiaria de PEG |
| M-03 | Calidad jurídica (I.1) | **Corregido** | Obligatoria y filtrada por tipo de persona (`calidades_por_tipo_persona`); «Otro» exige especificar |
| M-04 | Grupos prioritarios del FO-PB-501-B | **Corregido** | Catálogo `grupos_prioritarios_501_b` con las 8 opciones del formato |
| M-05 | CURP del comisariado y del representante | **Corregido** | CURP obligatoria y validada de Presidente, Secretario, Tesorero y representante legal |
| M-06 | Requisitos de núcleo con representante legal | **Parcial / por decidir** | PS-REQ-15 a 18, RHF-REQ-15 y CC-REQ-15 ya se vuelven obligatorios con representante legal. **Sigue la diferencia de criterio:** en CC y PSAHEM el acta de elección (CC-REQ-15 y PSA-REQ-13) se pide siempre; en PS y RHF solo con representante. D-47 lo deja como duda para el cliente |
| M-07 | Refrendo | **Corregido** | Folio anterior obligatorio. Si hay ejercicios anteriores cargados, se busca el expediente previo. MFS rechaza el refrendo y PEG el representante legal desde el servidor |
| M-08 | Vigencia de documentos | **Corregido** | Fecha de expedición obligatoria en los requisitos con vigencia: 3 meses en comprobantes; 90 días en PEG-REQ-08, 10 y 12. La foto de PEG debe medir exactamente 160 × 200 px |
| M-09 | PEG: FO-PB-502 y vigencia del órgano | **Corregido** | PEG ya no exige el FO-PB-502. La representación debe estar vigente en la fecha de recepción |
| M-10 | Criterios de PEG sin cotejo | **Corregido** | g) mujer e i) joven se calculan con el sexo y la edad |
| M-11 | Campos por modalidad opcionales | **Corregido** | Desglose obligatorio por modalidad (CC, PS y RHF), «Recursos a aprovechar» en MFS y año de navideñas en PS |
| M-12 | Dictamen factible contra el análisis cartográfico | **Corregido** | «No cumple» automático si la superficie está fuera de rango, el polígono fuera del municipio o falla una regla geométrica; se pide justificar los traslapes; la superficie factible tiene tope |
| M-13 | Cotejo jurídico solo del titular | **Corregido** | Se cotejan titular, Guardabosque, segunda persona beneficiaria, comisariado y representante. Ver N-05 |
| M-14 | Comité sin presupuesto y sin quórum | **Corregido** (3.ª revisión, `a2faf75`) | Sin presupuesto hay que confirmarlo expresamente; el acta registra quórum, asistentes y votación. **Pendiente:** el quórum viene marcado de antemano y se da por verificado si la petición no trae el campo oculto (N-03) |
| M-15 | MFS: formalización y RFN | **Corregido** | El contrato PSTF y la carta compromiso solo se piden en modalidades `etf_*`; el RFN se coteja con la solicitud y con la vigencia en el catálogo |
| M-16 | Verificación pública de acuses | **Corregido** (código en el PDF desde `ce5ba89`) | Exige sesión y permiso, o un código no adivinable; sin sesión solo muestra validez, folio y fecha. El código no aparece en el PDF (N-04) |
| M-17 | Reglas geométricas | **Corregido** | RHF: cada polígono de al menos 0.25 ha. PS (persona física): máximo 2 o 5 polígonos. Ver N-06 |
| M-18 | Predio existente | **Corregido** | Se coteja la CURP con la del titular; si coincide, se actualiza el contacto con historial |

### 3.3 Severidad baja y forma de trabajo

| ID | Estado | Cómo quedó |
| --- | --- | --- |
| B-01 | **Corregido** | Límites de año calculados con el ejercicio (`max_regla`) |
| B-02 | **Corregido** | Fecha de levantamiento futura rechazada en el formulario y en el servicio |
| B-03 | **Corregido** | La verificación exige un técnico de la Delegación del expediente |
| B-04 | **Por decidir** | GeoJSON y KML en MFS-REQ-17 quedan como supuesto configurable (D-47) |
| B-05 | **Corregido** | «¿Otro programa?» solo en PS, como en el formato |
| B-06 | **Corregido** | Correos de prueba con `@example.com` |
| B-07 | **Por decidir** | La transición `pagada → vale_entregado` quedó marcada como supuesto por confirmar (ROP 8.1.7 e) |
| P-01 | **Pendiente** | El trabajo sigue en una rama distinta de `main`; decide Joshua |
| P-02 | **Pendiente (empeoró)** | D-46 y ahora **D-47** también están repetidos con `prototipos` (N-07) |
| P-03 | **Pendiente (empeoró, ver T-02)** | Ahora son 10 archivos en conflicto (se agregó `pagos/vistas/solicitudes.py`) y siguen las dos migraciones `nucleo 0013` |
| P-04 | **Corregido** (3.ª revisión, `115fd32`) | `CAMBIOS_HU.md` se actualizó, pero `modelo.json` y la propuesta no. Con A-01 corregido, los criterios de las historias vuelven a valer tal como están; basta confirmarlo en `CAMBIOS_HU.md` |
| P-05 | **Corregido** | Las 16 pruebas nuevas llevan su identificador `test_hu_x_y_…` |
| P-06 | **Corregido en lo práctico** | Las correcciones vienen en 5 commits por área, cada uno con sus historias en el mensaje |
| P-07 | **Corregido** | El comportamiento vuelve a coincidir con R-12 |

---

## 4. Hallazgos de la segunda revisión (N-01 a N-07)

> **Estado en la tercera revisión.** N-01 a N-06 están **corregidos** (commits `a2faf75` y `ce5ba89`, con pruebas en `115fd32`). N-07 sigue pendiente y se amplía en T-02.

### N-01 · Los puntos de PSAHEM se capturan sin tope ni validación (media)

- **Estado:** **Corregido** en `a2faf75`: `validar_puntos_criterio` solo acepta las opciones de la tabla o de 0 al máximo, y rechaza negativos y valores que no son enteros. Prueba `test_hu_2_1_psahem_rechaza_puntajes_fuera_de_rango_o_invalidos`.
- **Dónde:** `sistema/dictamen/vistas/tecnico.py:36` toma `p-<criterio>` del formulario sin validar;
    `sistema/dictamen/tecnico.py:124-130` lo convierte con `int()` y lo suma.

- **Regla:** PSAHEM 8.1.2: cada criterio tiene un máximo y opciones fijas (por ejemplo, cobertura forestal con
    puntos según el rango; FSC 14 contra 5).

- **Problema:** se acepta cualquier entero: negativo, mayor que el máximo o que no esté entre las opciones de la
    tabla. Ese puntaje decide quién entra con recurso y el orden de la lista de espera (HU-2.3 y HU-6.1).

- **Corrección:**
    - Validar que los puntos estén entre las `opciones` del criterio, o entre 0 y `puntaje`.
    - Rechazar el dictamen si no se cumple.
    - Agregar una prueba `test_hu_2_1_…` con valores fuera de rango.

### N-02 · El contrato sigue ofreciendo «Firma electrónica (e.firma)» (media)

- **Estado:** **Corregido** en `ce5ba89`: la opción del contrato y su acuse dicen «Sello de integridad del sistema (no es e.firma)»; el campo del certificado solo aparece con esa opción. Prueba `test_hu_3_3_contrato_sello_etiqueta_honesta_sin_efirma`.
- **Dónde:**
    - `sistema/contrato/models/firma.py:20`: `ELECTRONICA = "electronica", "Firma electrónica (e.firma / sello digital)"`;
    - `sistema/contrato/firma.py:143` y `:261`: renglón «Certificado firma electrónica» en el acuse del contrato;
    - textos de ayuda en `contrato/models/firma.py:37-39` y `nucleo/models.py:701`.
- **Problema:** es la misma falla de A-06, ahora solo en el contrato, que es el documento con más peso legal. La
    persona usuaria puede creer que el contrato quedó firmado con la e.firma del SAT, cuando es un sello del
    servidor.

- **Corrección:** cambiar la etiqueta a «Sello de integridad del sistema (no es e.firma)», o quitar esa opción
    hasta que el cliente decida, y ajustar los textos del acuse del contrato.

### N-03 · El quórum se da por verificado de antemano (baja)

- **Estado:** **Corregido** en `a2faf75`: la casilla de quórum empieza sin marcar; quórum, asistentes y votación son obligatorios en el formulario y en el servicio. Prueba `test_hu_2_3_acta_exige_quorum_sin_premarcar_asistentes_y_votacion`.
- **Dónde:**
    - `sistema/dictamen/formularios/aprobacion.py:32` (`initial=True`);
    - `sistema/dictamen/vistas/aprobacion.py:80`: si la petición no trae `acta_con_quorum`, se toma como verificado;
    - el servicio `registrar_acta(..., quorum_verificado=True)` también lo da por verificado si nadie dice lo
        contrario.

- **Problema:** el acta puede decir «Quórum legal: verificado» sin que nadie lo haya revisado. Además, los asistentes
    y la votación son opcionales.

- **Corrección:**
    - Casilla sin marcar al inicio.
    - En el servicio, `quorum_verificado` sin valor por omisión.
    - Exigir los asistentes y la votación en las sesiones de aprobación.

### N-04 · El código de verificación no aparece en el PDF del acuse (baja)

- **Estado:** **Corregido** en `ce5ba89`: el código se calcula con el sello y se imprime en el pie del PDF con la ruta de consulta. Prueba `test_hu_1_1_codigo_verificacion_impreso_en_pdf_y_derivado_del_sello`.
- **Dónde:** `sistema/nucleo/firma_electronica.py:35`. `codigo_verificacion` se calcula con la huella del PDF, que
    existe hasta después de generarlo; `nucleo/templates/nucleo/acuse_pdf.html` no lo imprime.

- **Problema:** solo la vista de impresión del sistema muestra el código. Quien recibe el PDF no tiene con qué
    verificarlo sin sesión, y no se cumple «el código impreso en el acuse».

- **Corrección:** calcular el código con el sello (cadena original), que existe antes del PDF, e imprimirlo en el
    pie del PDF.

### N-05 · El cotejo jurídico por nombre bloquea por homónimos (baja; por confirmar)

- **Estado:** **Corregido** en `a2faf75`: si hay CURP en ambos lados, manda la CURP; la coincidencia solo por nombre es un aviso. Se resuelve con el motivo, de forma débil (ver T-01). El alcance sigue por decidir.
- **Dónde:** `sistema/dictamen/juridico.py:76-105`.
- **Problema:** basta con que el nombre normalizado de un integrante del comisariado, del representante o de la
    segunda persona beneficiaria sea igual al de alguien en el Listado de Incumplidas para que el dictamen no pueda
    ser «procedente», aunque las CURP no coincidan. Además, las ROP (8.1.1.1, fr. I y II) hablan de las personas
    beneficiarias incumplidas; no queda claro que alcance a los representantes.

- **Corrección:**
    - Si hay CURP en ambos lados, que mande la CURP.
    - Una coincidencia solo por nombre debería quedar como aviso que la Unidad Jurídica resuelve con motivo.
    - Confirmar con el cliente el alcance del cotejo.

### N-06 · Los límites de polígonos de PS están escritos en el código (baja)

- **Estado:** **Corregido** en `a2faf75`: los límites se leen de `reglas/PS.json` (`poligonos_maximos` con `hasta_ha`, `maximo_hasta`, `maximo_mas_de` y `excepto_tipos_persona`).
- **Dónde:** `sistema/recepcion/geometria.py:202`, donde están fijos `2`, `5` y el umbral de 1 ha.
- **Regla:** `AGENTS.md`, regla 6: los requisitos y límites salen de `reglas/*.json`. En `reglas/PS.json`,
    `poligonos_maximos` es solo un texto.

- **Corrección:** pasar los números a `reglas/PS.json` (por ejemplo,
    `{"hasta_ha": 1, "maximo": 2, "mas_de": 5, "excepto_tipos": [...]}`) y leerlos de ahí.

### N-07 · D-47 también está repetido y hay más conflictos al integrar (forma de trabajo)

- **Estado:** **Pendiente y ampliado** en T-02.
- La bitácora de la rama usa D-46 y D-47; en `origin/prototipos`, D-46 a D-50 ya existen con otras decisiones.
- `git merge-tree` con `origin/prototipos` da conflicto en 10 archivos: `AVANCE.md`, `contrato/firma.py`,
    `contrato/models/__init__.py`, `contrato/models/firma.py`, `modelo_datos.md` y `.mmd`, `nucleo/catalogos.py`,
    `nucleo/views.py`, `pagos/vistas/solicitudes.py` y `recepcion/views.py`.

- Siguen las migraciones `0013` repetidas en `nucleo`.
- **Corrección:** al integrar, renumerar las dos decisiones con los siguientes números libres (D-51 y D-52 si
    `prototipos` llega a D-50), regenerar las migraciones de esta rama sobre la base consolidada y volver a generar
    el modelo de datos. Lo autoriza Joshua.

---

## 5. Hallazgos de la tercera revisión

### T-01 · El homónimo se descarta buscando palabras en el motivo (baja)

- **Estado:** **Corregido** en `7f4d729`: casilla «Descarto la homonimia» y justificación obligatoria por cada coincidencia por nombre, guardadas en `DictamenJuridico.cotejo`; se quitó la búsqueda de palabras.
- **Dónde:** `sistema/dictamen/juridico.py:276-285` (función `dictaminar`). Las coincidencias solo por nombre
    (`avisos_nombre`) se dan por resueltas si el motivo normalizado contiene `HOMONIM`, `DESCART`, `DISTINT`,
    `DIFERENT`, `CURP` o `NO ES LA MISMA`.

- **Problema:** basta un motivo como «Documentación y CURP verificadas» para pasar el aviso, sin descartar de
    verdad la homonimia. Tampoco queda registro de cuál coincidencia se descartó ni por qué.

- **Corrección:** por cada coincidencia por nombre, una casilla «Descarto la homonimia» con su justificación,
    guardadas en `DictamenJuridico.cotejo`, y una prueba `test_hu_2_2_…` que la exija.

### T-02 · Chocan ahora 4 migraciones con `prototipos` y `main` (forma de trabajo)

- **Estado:** **Pendiente.** En la cuarta revisión se encontró una migración más en conflicto: `ejecucion 0005` contra `0005_consolidacion_c6`. Son 5 en total.
- Las correcciones agregaron `nucleo/migrations/0014_sello_integridad_etiquetas.py` y
    `contrato/migrations/0007_sello_integridad_etiquetas.py`. Esos números ya los usan
    `0014_consolidacion_c4_c5` y `0007_consolidacion_c2` en `prototipos`.

- Con `0013` (nucleo) y `0006` (contrato), ya repetidos, son cuatro choques.
- Además, `main` avanzó a `52628d7`, el mismo commit que `prototipos`: integrar con `main` da los mismos 10
    conflictos.

- Las dos migraciones nuevas solo cambian textos de ayuda y etiquetas. Al rehacer la rama sobre `main` conviene
    generarlas de nuevo, una sola vez, sobre la base consolidada.

### T-03 · Se reescribió el renglón D-47 de la bitácora (forma de trabajo)

- **Estado:** **Corregido** en `7f4d729`: tres renglones, D-47 a D-49, uno por ronda. Pero ahora son cuatro los números que chocan con `main` (D-46 a D-49; renglón 9 de la sección 2).
- **Dónde:** `documentacion/5_seguimiento/BITACORA.md`, renglón D-47 (commit `115fd32`).
- **Problema:** la segunda ronda de correcciones se agregó reescribiendo el texto del renglón D-47. `AGENTS.md`
    (sección 6) pide un renglón por decisión, y que un renglón no se borre sino que cambie de estado. Aunque el renglón
    es propio, se pierde cuándo se decidió cada parte.

- **Corrección:** al renumerar D-46 y D-47 (P-02), separar las dos rondas en dos renglones.

---

## 5 bis. Hallazgos de la quinta revisión (V-01 a V-04)

### V-01 · La e.firma no valida a la autoridad que emitió el certificado (media)

- **Estado:** **Corregido** en `7903d35` (ver W-03).
- **Dónde:** `sistema/nucleo/firma_electronica.py`. `cargar_certificado_x509` y `firmar_con_efirma` revisan
  vigencia y correspondencia entre llave y certificado, pero nunca el emisor. El generador de prueba crea un
  certificado autofirmado (`issuer_name(sujeto)`).
- **Problema:** cualquiera puede crear un certificado con el nombre, RFC y CURP de otra persona y firmar con él; el
  sistema lo acepta y muestra ese «titular» como verificado. La firma prueba que el documento no cambió, pero no
  quién firmó.
- **Corrección:**
  - Certificados de AC de confianza configurables en el sistema, sin conexión.
  - `cert.verify_directly_issued_by(ac)` al firmar y al verificar.
  - Revisar el uso de llave.
  - En la demostración, una AC de prueba que emita el certificado de `datos_prueba_programas/`.
  - Prueba `test_hu_3_3_…` que rechace un certificado autofirmado.

### V-02 · No se coteja al firmante con la persona que debe firmar (media)

- **Estado:** **Corregido** en `7903d35` (ver W-01 y W-02).
- **Dónde:** `sistema/contrato/firma.py` (`registrar_firma`) y el registro del acuse (`recepcion/views.py` →
  `nucleo/acuses.py`).
- **Problema:** el contrato de la persona beneficiaria se puede firmar con la e.firma de cualquier otra persona; el
  acuse del servidor público, con la de cualquiera. El RFC o la CURP del certificado se muestran, pero no se
  comparan.
- **Corrección:**
  - En el contrato, exigir que el RFC o la CURP del certificado sean los de la persona beneficiaria, su
    representante legal o un integrante del comisariado.
  - En el acuse, que sean los del usuario que lo emite (agregar el RFC o la CURP al usuario).
  - Prueba con un certificado de otra persona.

### V-03 · Procedimiento de la e.firma de la persona beneficiaria (baja)

- **Estado:** **Corregido** en `7903d35` y `42688a5`.
- **Dónde:** `sistema/contrato/templates/contrato/firma/firmar.html` y el manual, sección 5.3.
- **Problema:** la Delegación sube el `.key` y la contraseña de la persona beneficiaria. El sistema no los guarda
  (bien), pero la e.firma es personal e intransferible y el procedimiento no está escrito.
- **Corrección:** indicar en la pantalla y en el manual que la persona titular escribe su contraseña en ventanilla;
  más adelante, firma desde el portal.

### V-04 · La integración con `main` volvió a crecer (forma de trabajo)

- **Estado:** **Pendiente** (renglones 9 y 10 de la sección 2).
- La rama agregó `nucleo 0015` y `contrato 0008`, que chocan con `0015_consolidacion_c1_n1` y
  `0008_consolidacion_c1_n1` de `main`. Ahora son **7 migraciones repetidas**.
- Los archivos en conflicto subieron a **12**, porque ahora también chocan `AGENTS.md` y `MANUAL_DE_USUARIO.md`.
- La bitácora usa D-46 a D-50: **los cinco números** ya existen en `main`.
- El mensaje M-2 del tablero los cita.
- Detalle y pasos en el Paso 2 del enfoque.

---

## 5 ter. Hallazgos de la sexta revisión (W-01 a W-04)

Primero, lo verificado como correcto en `7903d35` y `42688a5`:

- AC de confianza configurables (`EFIRMA_AC_DIR`): se rechazan los certificados autofirmados y los de emisores no
    configurados (`verify_directly_issued_by`), se revisa el uso de llave y se rechaza un certificado de AC usado como
    firmante. La verificación vuelve a comprobar la AC.

- RFC y CURP del servidor público en `Usuario` (migración `nucleo 0016`); el acuse firmado se coteja contra el usuario
    que lo emite.

- Cotejo del firmante del contrato contra el titular, la persona beneficiaria y el comisariado.
- Procedimiento personal de la e.firma en la pantalla del contrato y en el manual.
- 6 capturas nuevas del manual.
- AC y pares de prueba en `datos_prueba_programas/firma_electronica/`: servidor, persona beneficiaria y uno
    autofirmado inválido. No hay llave privada de la AC en el repositorio.

### W-01 · El representante legal no puede firmar el contrato con su e.firma (media)

- **Dónde:** `sistema/contrato/firma.py:162`. `_identidades_firmantes_contrato` lee
    `datos.get("representante_legal")` como diccionario. El registro guarda la CURP del representante en
    `datos_solicitud["representante_curp"]` (`recepcion/formularios_dinamicos.py:554`), y la Unidad Jurídica ya la lee
    de ahí (`dictamen/juridico.py:74`).

- **Problema:** cuando firma el representante legal (opción «Su representante» de la pantalla), su certificado nunca
    coincide y el sistema rechaza la firma. Pasa en toda persona jurídica colectiva que firme por su representante.

- **Corrección:** leer `representante_curp` (y el RFC, si se agrega al registro) y probarlo con
    `test_hu_3_3_…`.

### W-02 · La segunda persona beneficiaria puede firmar en lugar del titular (baja)

- **Dónde:** `sistema/contrato/firma.py:165-167`.
- **Problema:** las ROP la definen como quien, «por imposibilidad del titular o por causa justificada», puede recibir
    el recurso y cumplir el contrato (MFS-REQ-03 y equivalentes). Ese cambio pasa por la sustitución aprobada por el
    Comité (HU-6.1). Hoy puede firmar el contrato del titular sin ese trámite.

- **Corrección:** quitarla de las identidades permitidas, salvo que exista una sustitución aprobada.

### W-03 · La AC de prueba se acepta por omisión (baja)

- **Dónde:** `sistema/probosque/settings.py`, donde `EFIRMA_AC_DIR` vale por omisión `datos/ac_confianza`, y esa
    carpeta trae `ac_prueba_probosque.cer`.

- **Problema:** un despliegue que olvide configurar la variable acepta los certificados de prueba como válidos. La
    única protección es una nota en el README de esa carpeta.

- **Corrección:** dejar vacía la carpeta por omisión y usar la AC de prueba solo en el `docker-compose.yml` de
    desarrollo y pruebas, o mostrar un aviso al arrancar con `DEBUG=False` si la AC de prueba está configurada.

### W-04 · El encabezado del registro contradice a R-1 (baja)

- **Dónde:** `sistema/recepcion/templates/recepcion/registrar.html:14` y la captura
    `documentacion/4_usuarios/capturas/01_registro_dinamico_documentos.png`.

- **Problema:** dice «Puede adjuntar los documentos en este mismo acto o marcar los pendientes como “Faltante” para
    complementar dentro del plazo de las ROP (5 días hábiles)». Desde `cfa8dc5`, el sistema bloquea el registro si
    falta un obligatorio; la tarjeta de la sección 6 de la misma pantalla sí lo dice bien.

- **Corrección:** cambiar el texto del encabezado y volver a tomar la captura.

---

## 6. Veredicto actualizado por historia de usuario

| HU | Título | 1.ª revisión | 2.ª revisión | 3.ª revisión | Qué queda | Revisión por módulo (5-dic) |
| --- | --- | --- | --- | --- | --- | --- |
| HU-1.1 | Registro de la solicitud | Parcial | Cumple | **Cumple** | M-06 y R-1 (bloqueo frente a 5 días de las ROP) por decidir; W-04 (texto del encabezado) | **Cumple** (con HU-1.2 como un solo paso; R-1 hecho, confirmar con PROBOSQUE; Z-05 en el texto) |
| HU-1.2 | Revisión del expediente | No cumple | Cumple | **Cumple** | — | **Cumple** (unida a HU-1.1; Z-05) |
| HU-1.3 | Ubicación del predio | Parcial | Cumple | **Cumple** | — | **Cumple** (visita de campo, Cambio 1) |
| HU-1.4 | Validación del expediente | Cumple, con observación | Cumple | **Cumple** | — | **Cumple** |
| HU-2.1 | Dictamen técnico | Parcial | Parcial | **Cumple** | — | **Cumple** (falta la prueba de trazabilidad, Z-04) |
| HU-2.2 | Dictamen jurídico | Parcial | Cumple, con observación | **Cumple** (T-01 corregido en `7f4d729`) | Alcance del cotejo por decidir | **Cumple** (cotejo a todos, N-05; confirmar) |
| HU-2.3 | Sesión de aprobación | Parcial | Parcial | **Cumple** | — | **Cumple** |
| HU-2.4 | Reasignaciones e incidentes | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-3.1 | Publicación y notificaciones | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-3.2 | Elaboración del contrato | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-3.3 | Firma del contrato | Parcial | Parcial | **Cumple** | W-01 (el representante legal no puede firmar con e.firma) y W-02; e.firma obligatoria por decidir | **Cumple** (W-01 y W-02 corregidos) |
| HU-3.4 | Entrega de planta | Cumple, con observación | Cumple, con observación | Cumple, con observación | B-07 (por decidir) | **Cumple** (B-07 aplicado; confirmar) |
| HU-4.1 | Envío de comprobaciones | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-4.2 | Verificación en campo | Cumple, con observación | Cumple | Cumple | — | **Cumple** (revisión satelital como apoyo, Cambio 2) |
| HU-4.3 | Evaluación de reportes | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-5.1 | Solicitud de pago | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-5.2 | Pago de la ministración | Parcial | Cumple | Cumple | — | **Cumple** |
| HU-5.3 | Entrega de cheques | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-6.1 | Lista de espera y sustituciones | Parcial | Cumple, con observación | **Cumple** | — | **Cumple** |
| HU-6.2 | Incumplimientos y reintegros | Cumple | Cumple | Cumple | — | **Cumple** |
| HU-6.3 | Cierre del ejercicio | Cumple | Cumple | Cumple | — | **Cumple** |

---

## 7. Resultado de las pruebas

### Sexta revisión (punta `42688a5`, 4-dic-2026, 22:55 a 23:35 h)

| Corrida | Resultado |
| --- | --- |
| `makemigrations --check --dry-run` | Sin migraciones pendientes (incluye la nueva `nucleo 0016`) |
| Batería rápida en paralelo | **662 pasan, 1 falla** (10 min 19 s): el recorrido completo del sprint 1 con PS (`test_sprint_1_recorrido_completo.py`) |
| La que falló, sola | **Pasa** (43 s) |
| Recorridos de navegador | **40 de 40 pasan** (12 min 57 s) |

**Lectura.**

- Es la mejor corrida de las seis: una sola falla a ratos (antes fueron 3, 7, 6 y 5), que pasa sola.
- Siguen pasando los 40 recorridos.
- Las pruebas nuevas de V-01 a V-03 (AC de confianza, certificado autofirmado, uso de llave y cotejo del firmante)
  pasan.
- **No hay una prueba del representante legal firmando con e.firma**; por eso W-01 no se detectó.


### Quinta revisión (punta `61305f0`, 4-dic-2026, 21:50 a 22:35 h)

Se reconstruyó la imagen de pruebas con la dependencia nueva `cryptography==44.0.2`.

| Corrida | Resultado |
| --- | --- |
| `makemigrations --check --dry-run` | Sin migraciones pendientes |
| Batería rápida en paralelo (`pytest -n 4 pruebas --ignore=pruebas/e2e`) | **658 pasan, 5 fallan** (11 min 33 s) |
| Las 5 que fallaron, solas | **Las 5 pasan** (1 min 8 s) |
| Recorridos de navegador (`pytest -p no:xdist pruebas/e2e`) | **40 de 40 pasan** (14 min 37 s), incluido el de HU-5.1 que falló en la cuarta revisión |

Las que fallaron en paralelo fueron:

- `test_hu_3_1_pantalla_de_publicacion_publica_y_avisa_en_la_bandeja_de_la_delegacion`
- `test_hu_3_3_existe_el_contrato_firmado_con_fecha_hora_y_dentro_del_plazo`
- `test_hu_5_2_el_cheque_solo_como_caso_excepcional_con_motivo`
- `test_hu_6_1_y_hu_2_4_comparten_el_registro_de_bajas_y_reasignaciones`
- `test_sprint_2_una_solicitud_se_publica_se_contrata_y_cobra_su_primera_ministracion[PS]`

**Lectura.**

- Por primera vez pasan los 40 recorridos de navegador.
- Las fallas de la batería rápida siguen el mismo patrón de las cuatro corridas anteriores: solo en paralelo, de
  noche, distintas cada vez, y pasan solas.
- Las pruebas nuevas de R-1 y R-6 pasan.
- Sigue pendiente repetir de día (renglón 12).

### Revisiones anteriores

> **Cuarta revisión (`7f4d729`): recorridos de navegador.** `pytest -p no:xdist pruebas/e2e` (4-dic-2026, 20:55 a 21:18 h): **39 de 40 pasan; falla `test_recorrido_hu_5_1.py::test_hu_5_1_recorrido_oficio_comprobante_y_envio_de_la_solicitud`**. No se pudo repetir sola con el código de `7f4d729`: al terminar, el árbol de trabajo ya tenía cambios sin commitear para R-1 y R-6 que importan `cryptography`, biblioteca que aún no está en la imagen de pruebas (`ModuleNotFoundError`). Tampoco se puede descartar que esos cambios en curso hayan afectado la corrida. **Pendiente:** cuando se commiteen R-1 y R-6 y se agregue `cryptography` a `requirements.txt` y a la imagen (`docker compose build`), correr de día la batería completa y los recorridos (renglón 12 de la sección 2). Lo que sigue es la batería rápida de la tercera revisión (`115fd32`).

Corridas del 4 de diciembre de 2026 sobre la punta `115fd32`, en el contenedor de pruebas, sin los recorridos de
navegador:

| Corrida | Resultado |
| --- | --- |
| `makemigrations --check --dry-run` | Sin migraciones pendientes («No changes detected») |
| Batería rápida completa en paralelo (`pytest -n 4 pruebas --ignore=pruebas/e2e`, 20:22 a 20:36 h) | **656 pasan, 6 fallan** (14 min 5 s) |
| Las 6 que fallaron, solas y sin paralelo | **Las 6 pasan** (1 min 27 s) |

Las que fallaron en paralelo fueron:

- `test_hu_3_2_el_modelo_debe_ser_del_programa_y_ejercicio_de_la_solicitud`
- `test_hu_2_4_la_baja_y_la_reasignacion_antes_de_publicar_se_reflejan_en_la_publicacion`
- `test_hu_5_2_pantallas_de_administracion_y_finanzas`
- `test_hu_6_1_el_acuerdo_no_se_registra_en_una_sesion_anterior_a_la_propuesta`
- `test_hu_6_3_el_padron_se_publica_sin_cuenta_con_las_columnas_de_las_reglas_y_se_actualiza_solo`
- `test_sprint_2_una_solicitud_se_publica_se_contrata_y_cobra_su_primera_ministracion[PS]`

**Lectura.**

- Las 6 pruebas nuevas de esta ronda (N-01 a N-06) pasan.
- Como en las revisiones anteriores, las fallas solo aparecen en paralelo, no se repiten al correrlas solas y son
  distintas en cada corrida: 3 en la primera, 7 en la segunda y 6 en esta. Ninguna falla se repitió en dos
  corridas.
- Las corridas fueron de noche (después de las 00:00 h UTC). La bitácora D-47 ya lo reconoce y pide repetir la
  batería de día.
- **Pendiente (renglón 12 de la sección 2):** repetir la batería completa de día antes de integrar. Si siguen las
  fallas, investigar si las pruebas comparten estado o dependen del reloj, sin cambiar el código del sistema solo
  para que pasen.

---

## 8. Límites de esta revisión

- Se revisaron los diffs de los 3 commits de corrección (`a2faf75`, `ce5ba89` y `115fd32`) y el código que tocan:
    dictamen, Comité, contrato, sello, geometría y reglas de PS.

- Lo demás se da por bueno con las revisiones anteriores y la batería.
- No se corrieron los recorridos de navegador ni se probó la interfaz a mano (casilla de quórum, ocultamiento del
    certificado en el contrato). Se verificó en el código y en las pruebas.

- Las líneas citadas son de la punta `115fd32`.

---

# Anexos · Detalle de las revisiones anteriores

Se conservan para consultar dónde estaba cada problema, la regla que incumplía y la corrección propuesta. El estado
actual de cada hallazgo está en las secciones 3 y 4; lo pendiente, en la sección 2. Los anexos A a D son de la primera revisión (commit `07584c0`); E y F, de la segunda. Las rutas y líneas de los anexos son del commit `07584c0` y pueden
haber cambiado.


## Anexo A. Cotejo de los formatos oficiales con el sistema (primera revisión)

### A.1 FO-PB-501-A (Solicitud Única; CC, PS, RHF y PSAHEM)

| Apartado del formato | Qué pide | En el sistema | Estado |
| --- | --- | --- | --- |
| Encabezado | Fecha de recepción, folio del programa, folios de refrendo o mantenimiento (2023-2025) | Fecha y folio automáticos; folios de refrendo solo si es refrendo y **opcionales** | Parcial (M-07) |
| I.1 Tipo de persona solicitante | Propietario, Poseedor, Núcleo Agrario, Sociedad, Otro | `calidad_juridica`, **no obligatoria** y sin cotejo con el tipo de persona | Parcial (M-03) |
| I.2 Denominación o razón social | Texto | `solicitante_nombre` | Cumple |
| I.3 Cargos | Persona solicitante o Presidente(a), Secretario(a), Tesorero(a) y segunda persona beneficiaria, cada uno con nombre(s) y dos apellidos | Comisariado completo en núcleos; la persona física da su nombre en un solo campo; **la segunda persona beneficiaria no se pide en núcleos agrarios** | Parcial (A-02, M-02) |
| I.4 Grupo prioritario | 7 opciones | Catálogo de 7 opciones, igual al formato | Cumple |
| II. Datos del predio | Nombre (según la documentación legal), municipio, población o localidad, PMF vigente Sí/No, Certificado Sí/No y tipo | Todo presente; localidad **opcional** | Parcial (M-01) |
| III.a PSAHEM | Superficie estatal; fondos concurrentes: año y superficie; observaciones | Presente; año y superficie obligatorios si responde Sí | Cumple |
| III.b RHF | Superficie total; RFI modalidad uno y dos; Bosques de Agua; Preservación 2023/2024/2025 | Presente; el desglose es **opcional** (solo se suma si se captura) | Parcial (M-11) |
| III.c PS | Superficie total; desglose de PFC (9 conceptos); mantenimiento 2023-2025; navideñas: año y superficie; ¿otro programa? Sí/No y dónde | Presente; año de navideñas **opcional**; desglose opcional | Parcial (M-11) |
| III.d CC | Superficie total; PFC maderable, navideña, reforestación | Presente; desglose opcional y sin cotejo con la modalidad | Parcial (M-11) |
| IV. Documentación | 11 documentos; «los requisitos 1 al 8 aplican para todos los programas» | Requisitos de `reglas/*.json`; en PS y RHF las actas de núcleo agrario son condicionales | Parcial (M-06) |
| Declaratoria | Texto literal de no litigio ni condicionante | **Texto distinto y recortado en cada programa** | No cumple (A-03) |

### A.2 FO-PB-501-B (Solicitud Única de MFS)

| Apartado | Qué pide | En el sistema | Estado |
| --- | --- | --- | --- |
| I.4 Grupo prioritario | 8 opciones, otras que las del 501-A: «Víctimas u ofendidas del delito» y, por separado, «Mujeres privadas de su libertad por resolución judicial» | Usa el catálogo del 501-A | No cumple (M-04) |
| II. Predio | Nombre del predio o predios, municipio, localidad, **superficie total del predio o predios** | Pide «Superficie solicitada»; predios adicionales en texto libre | Parcial |
| III.a ETF | Tipo de estudio y «recursos a aprovechar» en no maderable, combinado, UMA e informe preventivo | «Recursos a aprovechar» **opcional** | Parcial (M-11) |
| III.a Prestador | Nombre, RFN (libro, tipo, volumen, número, año), domicilio, teléfono, correo | Presente y obligatorio en las modalidades ETF | Cumple |
| III.b FSC | 5 opciones | Modalidades `fsc_*` | Cumple |
| IV.8 Polígono | «En formato shapefiles» | Acepta `.zip`, `.geojson` y `.kml` | Supuesto por registrar (B-04) |
| Declaratoria | Mismo texto que el 501-A | **Omite la cláusula de pago por captura de carbono** | No cumple (A-03) |

### A.3 FO-PB-502 (Registro de información de la persona solicitante o beneficiaria)

El formato dice: «**Es obligatorio el llenado de todos los campos** contenidos en el presente formato».

| Campo | ¿Se captura? | ¿Es obligatorio en el sistema? |
| --- | --- | --- |
| Primer apellido, nombre(s), fecha de nacimiento, sexo, tipo y folio de identificación | Sí | Sí |
| Segundo apellido | Sí | No (aceptable si la persona no lo tiene; conviene una opción «sin segundo apellido») |
| Estado civil, grado de estudios, entidad de nacimiento | Sí | **No** |
| Nacionalidad | Sí | No (se rellena «Mexicana» si se deja vacía) |
| CURP | Sí | Solo en persona física y en PEG; en núcleo agrario y persona jurídica no hay CURP de quien firma (M-05) |
| Teléfono fijo y teléfono celular | Sí | **No**, y sin formato de 10 dígitos |
| Correo electrónico | Solo en el campo general | **No** (el aviso de privacidad lo designa como medio de notificación) |
| Red social | Sí | No |
| Calle, colonia, código postal | Sí | Sí (código postal de 5 dígitos, sin comprobar que sea del Estado de México) |
| Número exterior, entre calles, otra referencia, localidad, municipio | Sí | **No** |
| Entidad | Sí | No (se rellena «Estado de México») |
| Aviso de privacidad | Casilla | Sí |

### A.4 PEG (sin formato en los anexos de las ROP)

| Lo que piden las ROP (8.1.1.2 a y b) | En el sistema | Estado |
| --- | --- | --- |
| Solicitud del núcleo con el **periodo de vigencia de representación**, firmada y sellada (PEG-REQ-01) | Fechas de inicio y fin; solo se comprueba que el fin no sea anterior al inicio, **no que la vigencia cubra la fecha de recepción** | Parcial (M-09) |
| Presidente, Secretario y Tesorero del comisariado | Obligatorios | Cumple |
| Guardabosque mayor de edad (PEG-REQ-13) | Se calcula con la CURP y la fecha de nacimiento | Cumple |
| Foto JPG de 160 × 200 px (PEG-REQ-17) | Solo revisa que sea JPEG; **no revisa las medidas** | Parcial (M-08) |
| No antecedentes penales y certificado médico de no más de 90 días (PEG-REQ-08 y 10) | Sin fecha del documento ni revisión de vigencia | No cumple (M-08) |
| FO-PB-502 | **No está entre los requisitos de PEG**; el sistema lo exige con el aviso de privacidad de otros programas | Dato extra sin fundamento (M-09) |
| Criterios de selección 8.1.2 a)-i) con puntaje | Se capturan como casillas, pero **no se suman ni ordenan** | No cumple (A-05) |

---

## Anexo B. Detalle de los hallazgos de la primera revisión

### B.1 Severidad alta

#### A-01 · El registro rechaza la solicitud si falta un documento (HU-1.1 y HU-1.2)

- **Dónde:**
    - `sistema/recepcion/servicios.py:205-209` («no se puede completar el registro ni generar acuse mientras falte
        documentación») y `:258-259`;
    - `sistema/recepcion/views.py:172` (`exigir_documentos=True`).
- **Regla:** ROP CC 8.1.1.2, fr. XIV (línea 4383), y su equivalente en los demás programas (líneas 762, 1724, 2987,
    5609, 7225 y 7242): «la Delegación… informará lo conducente conforme al acuse y contará con un término de cinco
    días hábiles a partir de la recepción… **generando el folio de solicitud correspondiente**; en caso de no
    complementar… se tendrá por desechada». Lo mismo dice la decisión R-12 de la bitácora, que sigue sin cambio de
    estado.

- **Problema:** al registrar, todo requisito obligatorio debe estar entregado. Por eso un requisito no puede quedar
    «faltante», que es uno de los tres estados del criterio 1 de HU-1.2. Además, el plazo `faltantes_ventanilla` y la
    nota del acuse (`servicios.py:355-361`) ya no se usan nunca, y el flujo «desechada por no complementar» quedó
    inalcanzable.

- **Corrección:**
    - Permitir registrar con requisitos «faltantes»: generar el folio y emitir el acuse con la lista de faltantes y la
        fecha límite (5 días hábiles, sin pasar de la fecha de cierre de la convocatoria).
    - Mantener el bloqueo solo para el **envío a la Dirección**, que ya existe en `problemas_para_enviar`.
    - Si se quiere conservar el bloqueo en ventanilla, debe decidirlo el cliente: anotarlo como duda en la bitácora y
        cambiar R-12.

#### A-02 · La segunda persona beneficiaria no se pide en núcleos agrarios ni se exige que sea del comisariado

- **Dónde:** `sistema/recepcion/formularios_dinamicos.py:329-335`. La condición `... and not es_nucleo` la omite.
- **Regla:** CC-REQ-03, PS-REQ-03, RHF-REQ-03 y MFS-REQ-03 (8.1.1.2, fr. III): «En los núcleos agrarios, la
    designación debe recaer en algún integrante del órgano del comisariado» (en MFS, también en sus suplentes).
    FO-PB-501-A y 501-B, apartado I.3, renglón «Segunda persona beneficiaria».

- **Problema:** en núcleos agrarios no se pide la segunda persona beneficiaria. En los demás tipos de persona no se
    comprueba nada de quien se designa.

- **Corrección:** exigirla en todos los tipos de persona de CC, PS, RHF, MFS y PSAHEM. En núcleo agrario,
    validar que su nombre coincida con el Presidente, Secretario o Tesorero (o un suplente, en MFS), por ejemplo con un
    selector entre los integrantes capturados.

#### A-03 · El texto de la declaratoria no es el del formato oficial

- **Dónde:** `sistema/datos/formularios_programas.json`, líneas 66, 91, 149, 203, 253, 300 y 348.
- **Regla:** FO-PB-501-A (líneas 12084-12089) y FO-PB-501-B (líneas 12186-12192) traen el mismo texto: no litigio,
    no gravamen, documentación no apócrifa, sin problemas de representación ni conflictos sociales, sin condicionante
    de restauración «derivado de autorizaciones de aprovechamiento forestal, de cambio de uso del suelo o de cualquier
    otro tipo, así como pago por servicios ambientales por concepto de captura de carbono de otras dependencias».

- **Problema:** cada programa tiene una paráfrasis distinta:
    - **PS y PSA** omiten toda la cláusula de condicionante;
    - **RHF** omite la de representación y lo de las autorizaciones y el pago por captura de carbono;
    - **MFS** omite lo de las autorizaciones y el pago por captura de carbono;
    - **CC** lo resume.

    Es una manifestación bajo protesta de decir verdad: lo que la persona acepta en el sistema no es lo que dice el
    formato.

- **Corrección:** un solo texto literal para todos los programas con el formato 501-A y el mismo para el 501-B,
    copiado del anexo y con su versión. Mostrarlo completo y guardar en `datos_solicitud` el texto aceptado y su
    versión.

#### A-04 · PSAHEM con certificación FSC: no aplica ni el monto ni la superficie máxima

- **Dónde:**
    - `sistema/nucleo/montos.py:201-207`: nadie llama a `monto_aprobado` con `condiciones`;
    - `sistema/recepcion/formularios_dinamicos.py:401`: `rango_superficie` se llama sin condiciones;
    - `sistema/dictamen/aprobacion.py:71-72`.
- **Regla:** ROP PSAHEM 7.1.1 y su tabla (`reglas/PSA.json`, montos y `por_categoria`):
    - Cuenca Alta: $3,500 por ha y hasta 400 ha; **$3,600 por ha y hasta 450 ha con FSC**;
    - Cuenca Media y Baja: $1,500 por ha; **$1,700 por ha con FSC**.
- **Problema:**
    - una solicitud de Cuenca Alta certificada de, por ejemplo, 420 ha se **rechaza al registrarla** («fuera del rango
        20 a 400 ha»);
    - a todo predio certificado se le calcula el monto sin FSC, en el Comité, el contrato y los pagos.

    El dato «predio certificado» sí se captura (`predio_extra.predio_certificado`), pero no se usa.

- **Corrección:**
    - Derivar la condición `certificacion_FSC` del expediente: predio certificado y PSA-REQ-17 entregado y validado.
    - Pasarla a `rango_superficie` y a `monto_aprobado` desde un solo lugar, por ejemplo una función
        `reglas.condiciones(expediente)`.
    - Agregar pruebas con 420 ha y FSC en Cuenca Alta.

#### A-05 · No hay puntaje en PSAHEM ni en PEG; la lista de espera no sigue el orden de las ROP

- **Dónde:**
    - `sistema/datos/dictamen.json`, `priorizacion` (solo trae CC);
    - `sistema/dictamen/aprobacion.py:22-35`, donde `clave_orden` desempata por fecha de registro;
    - `sistema/datos/formularios_programas.json:367-381`: casillas `peg_criterio_*` que nada lee.
- **Regla:**
    - PEG 8.1.2 a)-i) (líneas 8578-8596): puntos de 3 a 5 por criterio; «las personas designadas serán las que
        alcancen su mayor puntaje acumulado».
    - PSAHEM 8.1.2, criterios 1 a 12 con puntaje (hasta 200 puntos; el certificado FSC suma 14 contra 5).
    - HU-2.3, criterio 3, y HU-6.1, criterio 1: «en su orden».
- **Problema:** en PSAHEM y PEG las solicitudes se ordenan solo por fecha y hora de registro. Quién entra con
    recurso y quién queda en lista de espera no sigue las ROP.

- **Corrección:**
    - Calcular el puntaje con `criterios_seleccion` de `reglas/<CLAVE>.json`. En PEG, con lo capturado (cotejado,
        ver M-10); en PSAHEM, con lo que marca el dictamen técnico.
    - Guardarlo en el dictamen y ordenar con él.
    - Para MFS, PS y RHF, declarar sus criterios de priorización en `dictamen.json` o anotar en la bitácora que se
        ordenan solo por fecha.

#### A-06 · La «firma electrónica» no es una e.firma y recolecta la clave privada

- **Dónde:**
    - `sistema/nucleo/firma_electronica.py:18-44` y `:71-74`;
    - `sistema/nucleo/acuses.py` (todos los acuses salen con `firmado_electronicamente=True`);
    - `sistema/recepcion/templates/recepcion/registrar.html:508-509`, campo `firma_clave` («Clave / PIN»);
    - `sistema/contrato/firma.py:154-168`.
- **Problema:**
    1. El «sello digital» es un HMAC con `SECRET_KEY`: no usa la llave privada del firmante.
    2. El `.cer` no se lee como certificado X.509: no se revisa emisor, vigencia ni revocación. Cualquier archivo con
          extensión `.cer` vale.
    3. Sin certificado, la «serie» se arma con el nombre de usuario (`PBQ2026…`) y aun así el acuse se presenta como
          firmado electrónicamente.
    4. La pantalla pide la **clave o PIN de la e.firma** y el código la ignora: recolectar ese dato sin necesidad va
          contra la regla 5 de `AGENTS.md` (secretos).
    5. Si cambia `SECRET_KEY`, todos los sellos dejan de verificarse.
    6. En el contrato, el firmante es la persona beneficiaria, pero el sello se genera con la identidad del usuario de
          la Delegación.

- **Corrección:**
    - Llamarlo **«sello de integridad del sistema»**, no «firma electrónica» ni «e.firma».
    - Quitar el campo de clave o PIN y no presentar como firmado lo que no tiene certificado.
    - Si se quiere una e.firma real: firmar con la llave privada (`.key` del SAT) en el equipo de la persona, validar
        el certificado contra la cadena del SAT y consultar su estado. Esto es una decisión que el cliente debe tomar.

### B.2 Severidad media

#### M-01 · FO-PB-502: el sistema no exige todos los campos

- **Dónde:** `sistema/recepcion/formularios_dinamicos.py:342-357`.
- **Regla:** FO-PB-502 (línea 12282): «Es obligatorio, el llenado de todos los campos». El aviso de privacidad
    (líneas 12312-12315) designa el correo del formato para «oír y recibir todo tipo de notificaciones».

- **Problema:** solo 9 campos son obligatorios. Faltan estado civil, grado de estudios, entidad de nacimiento,
    teléfonos, correo, número exterior, localidad y municipio del domicilio. Nacionalidad y entidad se rellenan
    solas. El bloque del 502 no tiene campo de correo propio (ver tabla 3.3).

- **Corrección:**
    - Exigir todos los campos del formato.
    - En los que pueden no existir (segundo apellido, número interior, red social, teléfono fijo), poner una opción
        explícita «No tiene».
    - Agregar el correo al bloque del 502.

#### M-02 · La validación cruzada está incompleta

- **Dónde:** `sistema/recepcion/formularios_dinamicos.py:171-204` y `:336-372`.
- **Problemas:**
    - No se compara la **entidad de nacimiento** con la clave de entidad de la CURP (posiciones 12-13).
    - No se valida el **dígito verificador** de la CURP (posición 18).
    - No se compara el **nombre de la persona solicitante** (`solicitante_nombre`) con nombre(s) y apellidos del
        FO-PB-502 cuando es persona física.
    - No se revisa que el **código postal** sea del Estado de México (50000 a 57999) ni que los **teléfonos** tengan
        10 dígitos.
    - La **CURP de la persona cobeneficiaria de PEG** (`peg_cobeneficiaria_curp`) no pasa por `validar_curp`.
- **Corrección:** agregar estas comprobaciones, con sus pruebas `test_hu_1_1_…`.

#### M-03 · Calidad jurídica (I.1): no es obligatoria ni coherente con el tipo de persona

- **Dónde:** `formularios_dinamicos.py:290-291`, que la extrae pero nunca la valida.
- **Problema:**
    - Se puede registrar sin marcar Propietario, Poseedor, Núcleo, Sociedad u Otro.
    - Se puede registrar como núcleo agrario con calidad «propietario».
    - Se puede marcar «Otro» sin especificar.
- **Corrección:**
    - Hacerla obligatoria.
    - Limitar las opciones según el tipo de persona: núcleo agrario con «Núcleo Agrario»; persona jurídica con
        «Sociedad» u «Otro».
    - Exigir el texto cuando se marca «Otro».

#### M-04 · Los grupos prioritarios del FO-PB-501-B (MFS) no son los del formato

- **Dónde:** `sistema/datos/formularios_programas.json:4-12`. El catálogo es único para todos los programas.
- **Regla:** FO-PB-501-B, I.4 (líneas 12128-12138): 8 opciones. Son «Víctimas u ofendidas del delito» (sin «con
    perspectiva de género»), «Mujeres cuidadoras de hijas e hijos menores de edad» y, por separado, «Mujeres privadas
    de su libertad por resolución judicial».

- **Corrección:** catálogo de grupos por formato: `grupos_prioritarios` dentro del bloque de MFS.

#### M-05 · No se captura la CURP de quien representa a un núcleo agrario o a una persona jurídica

- **Dónde:** `formularios_dinamicos.py:368-370`, donde la CURP solo se exige si `es_fisica or es_peg`. El
    comisariado no tiene campos de CURP.

- **Regla:** CC-REQ-08, PS-REQ-08, RHF-REQ-08, PSA-REQ-08 y MFS-REQ-08 aplican también a núcleos agrarios y
    personas jurídicas (CURP actualizada). FO-PB-501-A, IV.2.

- **Problema:**
    - El FO-PB-502 de un núcleo se valida sin CURP con la cual cotejar fecha de nacimiento y sexo.
    - El cotejo jurídico contra el Listado de Incumplidas no tiene CURP de los integrantes.
- **Corrección:** CURP de cada integrante del comisariado y del representante legal, validada con `validar_curp`.

#### M-06 · Requisitos de núcleo agrario con representante legal: configuración incoherente entre programas

- **Dónde:**
    - `sistema/reglas/PS.json:193-196` (PS-REQ-15 a 18 con `condicion` de representante legal);
    - `sistema/reglas/RHF.json:422` (RHF-REQ-15);
    - `sistema/reglas/CC.json:119` (CC-REQ-15 sin `condicion`, aunque su texto dice «cuando se solicite por
        representante legal»);
    - `formularios_programas.json`: `requisitos_representante_legal` solo lista el requisito de persona física.
- **Regla:**
    - FO-PB-501-A, IV, puntos 5 y 6: actas de incorporación y de elección «para Ejidos y Comunidades», con la nota
        «los requisitos del número 1 al 8 **aplican para todos los programas**».
    - El cuerpo de las ROP de PS (líneas 5570-5577) las condiciona a que haya representante legal.
- **Problema:**
    - En CC el acta de elección se pide siempre; en PS y RHF puede marcarse «no aplica».
    - Si en PS o RHF se marca `con_representante_legal` para un núcleo, PS-REQ-15/16 y RHF-REQ-15 **no se vuelven
        obligatorios**, porque no están en `requisitos_representante_legal`.

- **Corrección:**
    - Agregar esos requisitos a `requisitos_representante_legal` de PS y RHF.
    - Registrar en la bitácora la contradicción entre el anexo y el cuerpo de las ROP como **duda para el cliente**, y
        aplicar la misma interpretación en los cinco programas.

#### M-07 · Refrendo: falta el folio anterior y no se comprueba la condición

- **Dónde:** `formularios_programas.json`, campos `folios_refrendo_anteriores` con `obligatorio: false`;
    `recepcion/servicios.py:139-185`.

- **Regla:** FO-PB-501-A, nota de IV (líneas 12076-12080): en refrendo se presenta la solicitud, la CURP y la
    documentación legal «**mencionando el folio del expediente donde se ubica dicha documentación**».

- **Problemas:**
    - El folio anterior es opcional.
    - No se comprueba que la persona o el predio hayan sido beneficiarios en un ejercicio anterior.
    - `permite_refrendo: false` (MFS) y `permite_representante_legal: false` (PEG) solo cambian el valor inicial del
        formulario; el servidor **no los hace cumplir**.

- **Corrección:**
    - Hacer obligatorio el folio anterior en refrendo y verificar que exista un expediente del predio en el ejercicio
        anterior.
    - Rechazar en `registrar_solicitud` un refrendo o un representante legal que el programa no permite.

#### M-08 · No se revisa la vigencia de los documentos al registrar

- **Dónde:** `recepcion/servicios.py:194-257`: la fecha del documento solo se pide para documentación en archivo
    de PROBOSQUE. En `formularios_dinamicos.py:89-96`, la foto de PEG solo se revisa por su cabecera.

- **Regla:**
    - Comprobante de domicilio de no más de 3 meses: plazo `vigencia_comprobantes` en `reglas/*.json`, 8.1.1.2,
        fr. V y XII.
    - No antecedentes penales y certificado médico de no más de 90 días naturales: PEG-REQ-08 y 10.
    - Foto JPG de 160 × 200 px: PEG-REQ-17.
- **Problema:** el plazo `vigencia_comprobantes` está en las reglas y no lo usa ningún código. Las medidas de la foto
    se presentan como «recomendadas», pero las ROP las fijan.

- **Corrección:**
    - Pedir la fecha de expedición en los requisitos con vigencia y compararla con la fecha de recepción usando el
        plazo de las reglas.
    - Validar las medidas de la foto (por ejemplo, con Pillow).

#### M-09 · PEG: dato extra sin fundamento y vigencia del órgano sin revisar

- **Dónde:** `formularios_programas.json:331-349` (`requiere_fo_pb_502: true`, formato `SOLICITUD-PEG`);
    `formularios_dinamicos.py:388-392`.

- **Problemas:**
    - El FO-PB-502 y su aviso de privacidad no están entre los requisitos de PEG (PEG-REQ-01 a 18), y ese aviso
        nombra las bases de datos de los otros programas, no las de PEG.
    - De la vigencia del órgano de representación solo se revisa que el fin no sea anterior al inicio. No se revisa
        que esté **vigente en la fecha de recepción** ni hasta la firma.

- **Corrección:**
    - Confirmar con el cliente qué formato usa PEG; si no hay FO-PB-502, no exigirlo o anotarlo como supuesto.
    - Exigir que `vigencia_representacion_fin` sea igual o posterior a la fecha de recepción.

#### M-10 · Los criterios de PEG se declaran sin cotejo con los datos

- **Dónde:** `formularios_programas.json:376-378`.
- **Problema:**
    - Se puede marcar «g) Participación de mujer como Guardabosque» con sexo H en el FO-PB-502.
    - Se puede marcar «i) Joven de 18 a 29 años» con una edad fuera de ese rango según la CURP.

    Cuando se corrija A-05, esos puntos se sumarían sin sustento.

- **Corrección:** calcular g) e i) a partir del sexo y la edad, sin casilla manual. Los demás criterios deben llevar
    un documento que los acredite o la revisión del área técnica.

#### M-11 · Campos que el formato pide por modalidad están como opcionales

- **Dónde:** `formularios_programas.json:113-117` (CC), `:171` (MFS, «recursos a aprovechar»), `:220-232` (PS) y
    `:271-276` (RHF); `formularios_dinamicos.py:409-418`, que solo suma el desglose si se capturó alguno.

- **Problema:**
    - El desglose de superficie por concepto no es obligatorio.
    - En CC no se coteja con la modalidad: se puede elegir «reforestación» y capturar superficie de PFC maderable.
    - En PS, el «Año de establecimiento» de mantenimiento de navideñas es opcional, aunque el formato lo pide.
    - En MFS, «Recursos a aprovechar» es opcional en no maderable, combinado, UMA e informe preventivo.
- **Corrección:** marcar estos campos con `obligatorio: true` en sus modalidades y validar que el desglose
    corresponda a la modalidad elegida.

#### M-12 · El dictamen técnico puede ser factible aunque el análisis cartográfico diga otra cosa; la superficie no tiene tope

- **Dónde:** `sistema/dictamen/tecnico.py:154-158`; `sistema/dictamen/aprobacion.py:71-73`.
- **Problemas:**
    - El renglón «Superficie» de la lista de verificación es `automatico: True`, pero se contesta a mano. Se puede
        dictaminar factible aunque el polígono esté fuera del rango, fuera del municipio o encima de otro expediente.
    - Si no se captura `superficie_factible_ha`, se toma la del polígono, **aunque sea mayor que la solicitada o que
        el máximo del programa**, y con ella se calcula el monto.

- **Corrección:**
    - Marcar automáticamente «no cumple» cuando `superficie_en_rango` es falso o el polígono está fuera del municipio,
        y pedir motivo cuando hay traslapes.
    - Limitar la superficie factible al menor de: polígono, superficie solicitada y máximo del programa.

#### M-13 · El cotejo jurídico solo revisa al titular

- **Dónde:** `sistema/dictamen/juridico.py:32-62`.
- **Regla:** HU-2.2, criterio 3; inelegibles 8.1.1.1, fr. I y II.
- **Problema:** en PEG, la persona beneficiaria es el **Guardabosque** (`persona_beneficiaria`) y no se coteja con
    el Listado de Personas Beneficiarias Incumplidas. Tampoco se coteja a la segunda persona beneficiaria ni a los
    integrantes del comisariado.

- **Corrección:** cotejar a toda persona que pueda recibir el recurso: titular, persona beneficiaria, segunda
    persona beneficiaria y representantes.

#### M-14 · Comité: sin presupuesto se aprueba a todas, y el acta no registra quórum ni votación

- **Dónde:** `sistema/dictamen/formularios/aprobacion.py:9-10` («Vacío = todas las factibles a la Lista de Personas
    Beneficiarias»); `sistema/dictamen/aprobacion.py:73-77` y `:139-201`.

- **Problemas:**
    - Si no se captura el recurso disponible, no hay lista de espera, sin aviso.
    - El acta no registra asistentes, quórum ni sentido de la votación. HU-2.3 es del rol «integrante del Comité»,
        pero solo la Secretaría Técnica actúa.

- **Corrección:**
    - Hacer obligatorio el recurso disponible, o mostrar un aviso que haya que confirmar.
    - Agregar al acta los asistentes, el quórum y la votación, según 9.4 de las ROP.

#### M-15 · MFS: la formalización no distingue modalidades y no valida el RFN

- **Dónde:** `sistema/datos/contrato.json` (`formalizacion_propia.MFS`) y `sistema/contrato/firma.py:55-57` y
    `:176-182`.

- **Regla:**
    - MFS-REQ-29 y MFS-REQ-30 son condicionales («en su caso»).
    - En las modalidades FSC no interviene un prestador para un ETF.
    - HU-3.3, criterio 2, pide el contrato de servicios técnicos **con el RFN**.
- **Problema:**
    - Se exigen el contrato PSTF y la carta compromiso también en las 5 modalidades FSC.
    - El RFN es texto libre: no se compara con el del prestador capturado en la solicitud (`psf_rfn_*`) ni con el
        catálogo `Tecnico` ni con su vigencia.

- **Corrección:**
    - Filtrar los elementos por modalidad.
    - Prellenar el RFN desde la solicitud y validar que el prestador esté `vigente`.

#### M-16 · La verificación de acuses es pública y los folios son consecutivos

- **Dónde:** `sistema/nucleo/views.py:144-151` (sin `@login_required` ni control de acceso); folio
    `AC-<año>-<consecutivo>` (`nucleo/models.py:715`).

- **Problema:** cualquiera, sin iniciar sesión, puede recorrer `AC-2026-000001`, `000002`… y ver de cada acuse:
    - el título,
    - el folio del expediente y el programa,
    - el nombre del firmante,
    - la cadena original.

    Va contra la regla 5 de `AGENTS.md` y el aviso de privacidad del FO-PB-502.

- **Corrección:**
    - Exigir sesión, o verificar con un código no adivinable impreso en el acuse (un token aleatorio o la huella)
        en lugar del folio.
    - Mostrar solo «válido o no válido» y la fecha.

#### M-17 · Las reglas geométricas no se revisan automáticamente

- **Dónde:** `sistema/recepcion/servicios.py:568-648` y `sistema/dictamen/tecnico.py:47-80`.
- **Regla:**
    - RHF: cada polígono de al menos 0.25 ha (`poligono_minimo_ha`, 8.1.1.1 c).
    - PS: como máximo 2 polígonos en superficies de 1 ha y 5 en las mayores (`poligonos_maximos`, 7.2).
- **Problema:** las reglas están en el JSON y ningún código las usa. El polígono se guarda como `MultiPolygon` sin
    contar ni medir sus partes.

- **Corrección:** revisarlas en `vista_previa_poligono` y `registrar_poligono`, y llevarlas al análisis cartográfico.

#### M-18 · Al registrar con un predio existente, se ignoran los datos nuevos de la persona solicitante

- **Dónde:** `sistema/recepcion/servicios.py:262-266`.
- **Problema:** con `folio_predio`, el titular es el que ya tenía el predio. La CURP, el RFC y el FO-PB-502
    capturados se validan, pero no se comparan con ese titular ni lo actualizan. Pueden quedar datos de otra persona.

- **Corrección:** comparar la CURP capturada con la del titular. Si cambió, pedir la acreditación de la nueva
    titularidad; si coincide, actualizar los datos de contacto con historial.

### B.3 Severidad baja

| ID | Hallazgo | Dónde | Corrección |
| --- | --- | --- | --- |
| B-01 | Valores de las reglas copiados en el JSON de formularios: año de establecimiento máximo 2022 en CC (debería salir de `ejercicio.anio − edad_minima_anios`), rangos 1990-2026 en PS, 2015-2026 en PSA y 1990-2030 en el RFN. Va contra la regla 6 de `AGENTS.md`: el ejercicio 2027 quedaría mal | `formularios_programas.json:116, 178, 232, 321` | Calcularlos a partir del ejercicio y de las reglas |
| B-02 | La fecha de levantamiento del polígono puede ser futura | `recepcion/forms.py:143-144` | Validar que no sea posterior a hoy |
| B-03 | El servicio de verificación (HU-4.2) acepta a un técnico de otra Delegación o a un prestador; solo el formulario los filtra | `ejecucion/verificacion.py:262-266` | Validar `tipo` y `delegacion` también en el servicio |
| B-04 | MFS-REQ-17 acepta GeoJSON y KML; el formato pide shapefile | `formularios_programas.json:152-156` | Registrarlo como supuesto en la bitácora o limitarlo a `.zip` |
| B-05 | Campos que no están en el formato oficial: «¿otro programa?» en CC y PEG (en el 501-A solo está en PS), datos del prestador en RHF, entidad certificadora FSC | `formularios_programas.json` | Marcarlos como datos adicionales del sistema |
| B-06 | Datos de prueba con correos de dominio de apariencia real (`serviciosforestales.mx`…) | `sistema/datos/tecnicos.json` | Usar `example.com` (regla 5) |
| B-07 | Nueva transición `pagada → vale_entregado` en PS y RHF justificada por «diagramas de secuencia», no por un numeral de las ROP | `datos/flujo_tramite.json:69`; `contrato/planta.py:38, 265` | Citar el numeral o anotarlo como supuesto o duda para el cliente |

---

## Anexo C. Forma de trabajo e integración (primera revisión)

| ID | Hallazgo | Regla |
| --- | --- | --- |
| P-01 | El trabajo está en la rama `cambios-en-procesos`; `AGENTS.md` dice que solo se trabaja en `main` | Regla 1 |
| P-02 | **D-46 está duplicado**: en `origin/prototipos`, D-46 es «Rediseño visual Bitácora Operativa». Hay que renumerar al integrar (siguiente número libre de D) | Sección 6, bitácora |
| P-03 | **Conflictos al integrar con `prototipos`**: 9 archivos en conflicto (`AVANCE.md`, `contrato/firma.py`, `contrato/models/__init__.py`, `contrato/models/firma.py`, `modelo_datos.md` y `.mmd`, `nucleo/catalogos.py`, `nucleo/views.py`, `recepcion/views.py`) y **dos migraciones `nucleo 0013`** (`0013_consolidacion_c6` contra `0013_acuse_cadena_original…`). `prototipos` ya consolidó la base a 65 tablas en 3FN (D-47 y D-50); esta rama regenera el modelo con 79 | Integración |
| P-04 | Cambia el comportamiento de HU-1.1 y HU-1.2 (se fusionan) con nota en `CAMBIOS_HU.md`, pero sin actualizar `modelo.json` ni la propuesta | Regla 7 |
| P-05 | Las pruebas nuevas (`pruebas/test_cambios_procesos.py`) no llevan el identificador de su historia (`test_hu_1_1_…`) | Regla 8 |
| P-06 | Un solo commit con cuatro tareas (CP-1 a CP-4) de varias historias | Regla 3 |
| P-07 | La decisión R-12 (5 días hábiles en ventanilla) queda contradicha por A-01 sin cambio de estado en la bitácora | Sección 6 |

---

## Anexo D. Resultado de las pruebas de la primera revisión

Se corrió la batería rápida de la rama, sin los recorridos de navegador, en el contenedor de pruebas:
`pytest -n 4 pruebas --ignore=pruebas/e2e` (4 de diciembre de 2026, de 17:25 a 17:53 h del centro de México).

| Corrida | Resultado |
| --- | --- |
| Batería completa (en paralelo) | **646 pasan, 3 fallan** (10 min 50 s) |
| Las 3 que fallaron, solas | Pasan `test_hu_2_4_reasignacion_sigue_el_orden_de_la_lista_de_espera` y el recorrido del sprint 2 con MFS y RHF; **falla el de PEG** (eventos de la bitácora en otro orden) |
| `test_sprint_2_recorrido_completo.py` completo, otra vez | 5 pasan; **falla el de PS**: «La firma no puede ser anterior al envío del contrato a la Delegación» |

Fallas de la corrida completa:

- `test_hu_2_4.py::test_hu_2_4_reasignacion_sigue_el_orden_de_la_lista_de_espera`
- `test_sprint_2_recorrido_completo.py::…[MFS]` y `…[RHF]`: el orden de los estados en la bitácora no es el esperado.

**Lectura.** Las fallas cambian de programa en cada corrida: dependen del reloj y no de los datos. Hay dos síntomas:

- eventos con la misma fecha y hora que salen en otro orden;
- una firma registrada «antes» del envío del contrato en el mismo segundo.

Las corridas fueron cerca de las 00:00 h UTC (18:00 h del centro), y `AGENTS.md` ya advierte que hay pruebas de
fechas que fallan a ratos de noche. Aun así, esto **contradice lo que dice la bitácora de la rama** («649 rápidas en
verde»). Antes de integrar, hay que repetir la batería de día y, si siguen las fallas, revisar si el sello que ahora
se genera en cada acuse (A-06) cambia el orden o el tiempo de los registros. No se debe cambiar el código del
sistema para que pasen pruebas que fallan a ratos (sección 7 de `AGENTS.md`).

**Las pruebas no detectan los hallazgos de severidad alta.** La batería pasa aunque existan A-01 a A-06, y en el
caso de A-01 la prueba nueva `test_registro_fusionado_bloquea_sin_documentos_y_no_genera_acuse` afirma justo el
comportamiento que contradice las ROP. Cada corrección debe llevar su prueba con el identificador de su historia.

---

## Anexo E. Resumen de la segunda revisión

Se revisaron contra el código, uno por uno, los 38 hallazgos de la primera revisión, y se buscaron problemas nuevos
en lo que agregaron las correcciones.

| Estado | Cantidad | Hallazgos |
| --- | --- | --- |
| **Corregido** | 29 | A-01 a A-05; M-01 a M-05; M-07 a M-13; M-15 a M-18; B-01 a B-03, B-05 y B-06; P-05, P-06 y P-07 |
| **Parcial** | 3 | A-06, M-06 y M-14 |
| **Por decidir con el cliente** (registrado en D-47) | 2 | B-04 y B-07 (más la parte pendiente de A-06 y M-06) |
| **Pendiente** | 4 | P-01, P-02, P-03 y P-04 (forma de trabajo e integración) |
| **Nuevos** | 7 | N-01 a N-07 (sección 4): 2 de severidad media, 4 baja y 1 de forma de trabajo |

Lo más importante:

1. **Los seis hallazgos de severidad alta quedaron atendidos.** Cinco están corregidos y verificados en el código y
      con pruebas nuevas: faltantes en ventanilla con plazo de 5 días, segunda persona beneficiaria del comisariado,
      declaratoria literal, PSAHEM con FSC y puntaje de PSAHEM y PEG. El sexto (A-06) queda **parcial**: los acuses ya
      dicen «sello de integridad», pero **el contrato sigue ofreciendo «Firma electrónica (e.firma / sello digital)»**
      (N-02).
2. **Hallazgo nuevo de severidad media (N-01):** los puntos de cada criterio de PSAHEM se capturan en el dictamen
      técnico sin tope ni validación. Se puede escribir 999 o un número negativo, y eso decide el orden del Comité.
3. **La integración con `prototipos` sigue pendiente y empeoró un poco:**
      - ahora son 10 archivos en conflicto;
      - hay dos migraciones `nucleo 0013`;
      - D-46 y **D-47** están repetidos con otras decisiones de `prototipos` (N-07).

---

## Anexo F. Resultado de las pruebas de la segunda revisión

Corridas del 4 de diciembre de 2026 sobre la punta `1c2ff5d`, en el contenedor de pruebas, sin los recorridos de
navegador:

| Corrida | Resultado |
| --- | --- |
| `makemigrations --check --dry-run` | Sin migraciones pendientes («No changes detected») |
| Batería rápida completa en paralelo (`pytest -n 4 pruebas --ignore=pruebas/e2e`, 19:27 a 19:39 h) | **649 pasan, 7 fallan** (11 min 46 s) |
| Las 7 que fallaron, solas y sin paralelo | **Las 7 pasan** (40 s) |

Las que fallaron en paralelo fueron:

- `test_hu_2_4_trazabilidad`
- `test_hu_3_2_ya_no_figura_como_pendiente_en_la_pestana`
- `test_hu_4_1_sin_contrato_firmado_no_hay_comprobaciones`
- `test_hu_3_3_registro_de_la_firma_por_pantalla_y_pestana_contrato`
- `test_hu_5_2_no_se_acepta_una_solicitud_cuyos_soportes_ya_no_estan_completos`
- `test_hu_6_2_baja_por_cheque_vencido_sin_cobrar`
- `test_sprint_1_una_solicitud_recorre_recepcion_validacion_dictamenes_y_aprobacion[PSA]`

**Lectura.** Las 16 pruebas nuevas de las correcciones pasan. Las fallas no se repiten al correrlas solas y cambian
de una corrida a otra; en la primera revisión fueron otras 3. Por eso parecen fallas a ratos de la corrida en
paralelo o de la hora: las corridas fueron después de las 00:00 h UTC, el caso que ya advierte `AGENTS.md`. Aun así:

- La bitácora D-47 dice «656 rápidas en verde», y eso no se reprodujo.
- En la primera revisión fallaron 3 y ahora 7; conviene investigar si las pruebas de la rama comparten estado o
  dependen del reloj, sobre todo las de acuses y firmas, que ahora generan un sello en cada registro.
- **Antes de integrar, hay que repetir la batería completa de día.** No se debe cambiar el código del sistema solo
  para que pasen pruebas que fallan a ratos (sección 7 de `AGENTS.md`).
