# Notas sobre el plan unificado (W-54) · 11 de diciembre de 2026

[Plan vigente](../REVISION_UI_Y_PROCESOS_11_DIC.md) · [Revisiones originales](ANTECEDENTES.md)

Estas notas revisan el plan unificado y la segunda revisión (sección 8 de los antecedentes) contra el código del
corte `8c1eb9d`. No cambian el plan. Son observaciones y ajustes propuestos para que Joshua decida cuáles se
aplican. Las rutas parten de `sistema/`.

## 1. Los hallazgos nuevos se confirman en el código

Se revisaron los once hallazgos RU-22 a RU-32 en el código. Todos tienen la causa que describe la segunda
revisión. Es una revisión de lectura, no una repetición de las pruebas temporales que se hicieron.

| Hallazgo | Causa comprobada |
| --- | --- |
| RU-22 · Acta «No cumplido» y resultado «Cumple» | `ejecucion/verificacion.py` (~242–256) decide solo con superficie, sobrevivencia e incidencias. `ejecucion/verificador_campo.py` guarda la lista de compromisos en `verif.datos` después de calcular el resultado. El detalle del acta lleva el estado de cada compromiso, pero no su nota. |
| RU-23 · PEG «No entregó» con plazo abierto | `ejecucion/obligaciones.py::fecha_limite_periodo` usa el 5.º día hábil del mes siguiente. `ejecucion/reportes.py::situacion` marca «No entregó» en cuanto termina el mes. `enviar_evaluacion` solo espera a que acabe el mes. |
| RU-24 · Sin acuse si la visita se programa primero | `recepcion/servicios.py`: tanto la emisión del acuse al completar (`revisar_requisito`) como el bloqueo en `problemas_para_enviar` exigen `estado == "recibida"`. |
| RU-25 · Terreno opcional sin salida | `recepcion/campo.py::programar_visita` y la publicación en la cola exigen el terreno declarado si no hay polígono vigente. El registro sí asigna con `permitir_sin_terreno=True`. |
| RU-26 · Primera visita de MFS-ETF tratada como corrección | El registro llama a `registrar_poligono` con el ZIP (`recepcion/servicios.py` ~625–647). Desde ese momento `poligono_vigente` existe y `programar_visita` pide el motivo de la corrección. |
| RU-27 · Devolución cerrada sin sustituir el archivo | El aviso de faltantes cambia el estado a «Faltante», pero conserva `documento_id`. `revisar_requisito` acepta «Entregado» sin archivo nuevo cuando ya hay `documento_id`. |
| RU-28 · PEG acepta meses anteriores al contrato | `ejecucion/comprobaciones.py::periodos` ofrece todos los periodos del ejercicio; solo rechaza los futuros. `reportes.py` cuenta desde el mes de la firma. |
| RU-29 · El acuse sigue identificando el archivo anterior | La actualización reemplaza el registro y no emite un comprobante de la nueva versión. Plausible por el código; no se repitió. |
| RU-30 · Validación sin asignar oculta | `nucleo/views.py` (~579–588): «Mis pendientes» cuenta cualquier asignación vigente y «Sin asignar» excluye cualquier asignación vigente, sin importar la etapa. |
| RU-31 · «Tomar» oculto y filtros perdidos | La celda de asignación de `_tabla_bandeja.html` lleva `d-none d-xl-table-cell`. `tomar_expediente` redirige a `next` o a la bandeja general. |
| RU-32 · Acciones imposibles en PEG y MFS | `pagos/registro.py` (~68) sugiere «Emitir el oficio de solicitud de pago» sin consultar `solicitudes.pide_oficio`. El caso de MFS es un riesgo de asignación manual; no se repitió. |

La segunda revisión también acierta en dos observaciones sobre la primera:
- El resumen de la primera revisión decía «2 altas, 5 medias y 14 bajas», pero su tabla tiene 2, 4 y 15. Vale la tabla.
- En RU-02 no conviene eximir en bloque `claves_auto`, porque incluye condiciones sin archivo y puede ocultar faltantes reales.

## 2. Problemas de las pruebas

La segunda revisión concluyó que varias pruebas no comprueban bien lo que dicen probar. Se revisó cada punto en el
código. **El resultado más importante es que casi todos los errores graves pasaron la batería por un atajo
concreto de las pruebas.** Cada atajo salta justo el tramo donde está el error:

| Atajo de prueba (comprobado) | Error que dejó pasar |
| --- | --- |
| `pruebas/e2e/_flujo_operacion.py:60` asigna la visita con `permitir_sin_terreno=True`. | RU-25: la pantalla no deja asignar sin terreno. |
| `_flujo_operacion.py:70` escribe los vértices directamente en el campo oculto `vertices_json` con `page.evaluate`. | No se prueba el dibujo ni la carga en el mapa del técnico. |
| `_flujo_operacion.py:114–115` registra los dictámenes técnico y jurídico con servicios. | Las pantallas de dictamen solo se prueban por separado. |
| `_flujo_operacion.py:152` fuerza `comprobacion_enviada` con `update()` y solo comprueba que el folio aparezca en `/verificacion/`. | RU-22: nadie llena la lista de compromisos ni mira el resultado ni el soporte de pago. |
| `test_hu_1_4.py::…reenvio` siempre adjunta una copia nueva del plano. | RU-27: no se prueba reenviar sin sustituir. |
| `test_hu_8_11_periodos_desde_firma_y_quinto_dia_habil` dice que junio vence el 7 de julio. `test_hu_4_3_queda_identificado_quien_no_entrego_su_reporte` exige «No entregó» automático el 1 de julio. Las dos pasan. | RU-23: cada prueba protege una mitad de una regla contradictoria. |
| `test_cambios_procesos.py::test_hu_5_1_interfaz_oculta_archivos…` comprueba que la sección del oficio no aparezca en PEG, pero no revisa el «siguiente paso». | RU-32: la sección está oculta, pero se sigue recomendando. |
| `test_cierre_tecnico_interfaz.py::_sin_prohibidos` devuelve `[]` cuando la respuesta no es 200. | RU-03 y RU-04: los 404 y 403 de enlaces visibles nunca fallan. |
| `pruebas/e2e/conftest.py` abre todos los avisos de la bandeja. En `e2e/` hay **204** `page.goto` y solo **5** van a la bandeja. | RU-30 y RU-31: casi ningún recorrido busca la tarea como lo haría una persona. |
| `pruebas/e2e/_guia.py::registrar` envía el registro de las guías con el cliente de Django, no con el navegador. | En las guías no se prueba el formulario real; `_flujo_ventanilla.py` sí lo prueba, con otros datos. |
| `_guia.py:79` usa `date.today()`, mientras el sistema valida con `America/Mexico_City`. | Riesgo sin reproducir: si el contenedor está en UTC, después de las 18:00 locales la fecha «de hoy» sería mañana. |
| Las guías CC, PS y PEG cambian a Jurídica sin esperar a que termine de guardarse la versión nueva del contrato. | RU-21: fallos intermitentes que hacen dudar de toda la batería. |

Además, 14 archivos de prueba cambian datos con `update()`. La mayoría solo preparan plazos, hitos o
notificaciones, y eso es válido. Habría que revisar los que **saltan un estado del trámite**:
`_flujo_operacion.py:152`, `test_recorrido_tropiezos_s2.py:61 y 73`, `fixtures_m3.py:179` y `test_hu_5_1.py:175–176`.

Dos puntos de la segunda revisión no son defectos, sino decisiones documentadas que conviene recordar:
- El PDF ligero en la batería normal está decidido (`conftest.py`, `PDF_REAL=1` antes de cada entrega).
- Los avisos abiertos tienen su propia prueba de plegado (`test_bandeja_avisos_plegables`, D-49).

El riesgo de ambas es el mismo: la batería verde no dice nada de lo que esas decisiones saltan.

## 3. Lo que la segunda revisión sugiere sobre las pruebas

| Sugerencia | Dónde está | Opinión |
| --- | --- | --- |
| Empezar cada arreglo con una prueba que reproduzca el error. | 8.5, paso 1 | De acuerdo. Es la regla más útil: la prueba debe fallar antes del arreglo y pasar después. |
| Esperar el guardado y el identificador de la versión antes del relevo a Jurídica, también en la guía de PEG. | U02 | De acuerdo. Es la causa probable de RU-21. |
| Sin pausas fijas ni reintentos ocultos; guardar el primer intento aparte de las repeticiones. | U02, U17, U48 y sección 19 | De acuerdo. Un reintento automático convierte un fallo real en un éxito silencioso. |
| Diagnosticar las caídas en paralelo (P-33 y volumen) con tiempos y recursos, y separarlas solo si se justifica. | U17 | De acuerdo. Coincide con la regla de Joshua del 16-nov: en serie solo lo que sea más fiable así. |
| Corregir `date.today()` en `_guia.py` para usar la hora del centro. | U17 y 8.3 | De acuerdo. Cuesta una línea y quita un fallo que depende de la hora. |
| Recorridos por rol que empiecen en la bandeja con preferencias nuevas, usen solo controles visibles y comprueben la tarea en la cuenta siguiente. | 8.3 y sección 19 | De acuerdo, sin sustituir los recorridos actuales. Basta uno por rol y programa. |
| En U41–U46, no forzar estados, no escribir vértices en campos ocultos ni saltar con URL directas. | Sección 19 | De acuerdo para esos seis recorridos de cierre. Las pruebas de servicios pueden seguir usando atajos, porque son las rápidas. |
| Revisar aparte los enlaces que cada pantalla ofrece y la respuesta esperada por rol, incluidas las rutas restringidas. | 8.3, U14 | De acuerdo. `_sin_prohibidos` es para textos, no para permisos. |
| Comparar el contenido y la huella del documento con su acuse, incluida una segunda versión. | 8.3, U13 | De acuerdo. |
| Medir tiempo y consultas por página al añadir «Qué sigue» (con 36 y 276 solicitudes). | 8.3, U30 | De acuerdo. Hoy la bandeja carga la lista completa antes de paginar. |
| Nuevas guías de navegador para MFS, RHF y PSAHEM. | U42, U44 y U45 | De acuerdo. Son lentas: conviene marcarlas como pesadas para el reparto en paralelo. |

**Lo que agregaría:**
1. **Resolver la contradicción de RU-23 en las pruebas.** Con la decisión A2, una de las dos pruebas tiene que
   cambiar, y en el mismo commit que el código. Hoy cualquier arreglo romperá una de las dos.
2. **Una revisión de atajos al cerrar cada tarea.** Si la prueba de la historia usa `update()`, servicios o
   `permitir_sin_terreno`, anotar en la ficha qué tramo no cubre y qué otra prueba lo cubre.
3. **Ampliar `_sin_prohibidos` o crear una prueba hermana.** Por cada enlace visible de una pantalla, la misma
   cuenta debe obtener 200. Esto cubre RU-03 y RU-04 de forma permanente.

## 4. El cambio a «Cómo retomar» en AVANCE.md

La primera lectura lo marcó como un problema. **Se retira esa objeción.** El texto anterior mandaba descartar la
tarea con `git stash` o `git restore` si fallaban las pruebas. Eso tiene dos problemas:
- Choca con `AGENTS.md`: la línea 140 prohíbe «limpiar» el árbol si hay cambios ajenos, y la sección 8 prohíbe
  guardar aparte o descartar trabajo de otro agente.
- Con pruebas intermitentes (RU-21 y las caídas en paralelo), un fallo no demuestra que el trabajo esté mal.

Queda un detalle: el archivo local de instrucciones del proyecto todavía dice «terminarla o descartarla». Conviene
alinearlo con `AGENTS.md`.

## 5. Ajustes propuestos al plan

1. **Un lote rápido sin dependencias.** Las etiquetas, el CP que llena el municipio, las opciones únicas y el
   título de PEG están en U25. U25 depende de U24 y U19, que a su vez esperan las decisiones A3 y A4 del cliente.
   Propongo sacar a un lote propio, sin decisiones pendientes, RU-04, 08, 09, 10, 11, 13, 15, 16, 18, 19 y 20.
2. **Que A1 y A2 no detengan los arreglos P0.**
   - RU-22: no presentar «Cumple» mientras haya compromisos incumplidos sin resolver, sin sanción automática.
   - RU-23: usar en todos lados la fecha ya configurable del 5.º día hábil (D-105).
   - Al cliente solo le queda decidir la consecuencia de cada incumplimiento y cómo se rectifica un envío al CASPEG.
3. **Un esquema de trabajo más ligero si son pocas personas.** El plan tiene 48 tareas, 8 frentes y fichas con
   reservas por ruta. Sirve si trabajan varios agentes a la vez. Con un equipo de cuatro, juntaría frentes y dejaría
   las fichas como opcionales.
4. **Quitar los números de página del MD.** El MD cita «Págs. 5 a 7», que solo existen en el PDF. Mejor usar los
   enlaces a cada sección.
5. **Identificadores de la bitácora.** La primera revisión reservó P-91 a P-111, que nunca se registraron; el
   plan usa solo W-54. Hay que decidir si se registran o se descartan.
6. **Rama de trabajo.** U01 señala bien que la regla dice `main` y que el trabajo está en `mejoras-operacion`.
   Joshua debe decidirlo antes de empezar.
