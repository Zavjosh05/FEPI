# Secuencia de prueba del sprint 3

Cómo simular a mano, en el navegador, todas las funciones del sprint 3 (ejecución y verificación, seguimiento y cierre, y la
Calculadora) con los datos de prueba de esta carpeta. Cada escenario dice quién entra, qué hace, con qué archivo y **qué debe
pasar**; si el sistema hace otra cosa, es un hallazgo.

El recorrido parte de la **demostración**, que deja cada caso del sprint 3 a medio camino en su calendario de 2026. Cubre los
envíos de la persona beneficiaria por el portal y en ventanilla, la verificación en campo y la segunda ministración, los
reportes de Guardabosques con el CASPEG, la lista de espera y el desistimiento, la prórroga de MFS, las omisiones y el
reintegro, el cierre del ejercicio con su padrón y su informe, y la Calculadora. Para llegar a «contrato firmado» y «pagada»
desde cero están las secuencias del [sprint 1](../../sprint_1/datos_prueba/SECUENCIA_DE_PRUEBA.md) y del
[sprint 2](../../sprint_2/datos_prueba/SECUENCIA_DE_PRUEBA.md).

## 1. Qué datos de prueba hay

| Fuente | Qué trae | Para qué sirve |
| --- | --- | --- |
| **Demostración** (`cargar_demo`, se carga sola al levantar el sistema) | Los seis programas en distintos pasos del trámite, con un calendario simulado de 2026 cuya fecha de corte es **el día en que se carga**: comprobaciones enviadas por el portal y en ventanilla, verificaciones con ajuste e incidencia, reportes de Guardabosques evaluados y por evaluar, una lista de espera con sustitución, desistimiento y reasignación, una prórroga de MFS por resolver, una cancelación con reintegro depositado y el cierre de RHF y del PEG (detalle en el Manual de usuario, sección 14) | Ver cada pantalla con datos y hacer los pasos que la demostración deja pendientes |
| **Esta carpeta** (`documentacion/3_sprints/sprint_3/datos_prueba/`) | Doce documentos PDF de prueba y dos polígonos difíciles | Subir archivos en cada paso del sprint 3 y probar la carga de polígonos que faltaba (G-04) |
| **Datos de los sprints 1 y 2** | Polígonos, requisitos y fichas (sprint 1); contrato firmado, carta compromiso, comprobante de cuenta y documentos de sesión (sprint 2) | Llevar una solicitud nueva hasta el pago |
| **Pruebas automáticas** (`sistema/pruebas/`) | Más de 600 pruebas que crean sus propios datos; entre ellas, los recorridos de cada historia del sprint 3 por la interfaz y un programa completo de la solicitud al padrón en los seis programas | Comprobar el sistema sin intervención (Guía de inicio, sección 1.8) |

### Contenido de esta carpeta

| Archivo | Qué es y dónde se usa |
| --- | --- |
| `documentos/informe_final_de_actividades.pdf` | El Informe Final que envía la persona beneficiaria (portal o ventanilla, HU-4.1) |
| `documentos/informe_final_firmado.pdf` | El documento de la verificación en campo, firmado por la persona y el personal comisionado (HU-4.2) |
| `documentos/acta_caso_fortuito.pdf` | El documento que avala una incidencia de la verificación (HU-4.2) |
| `documentos/reporte_mensual_guardabosque.pdf` | El reporte mensual de un Guardabosque (HU-4.1 y HU-4.3) |
| `documentos/acuse_de_deposito.pdf` | El acuse de recibo del depósito que la Delegación recaba del Guardabosque (HU-4.3) |
| `documentos/bitacora_programa_de_manejo.pdf` | El entregable de MFS en estudios técnicos forestales (HU-4.1 y HU-4.2) |
| `documentos/escrito_de_desistimiento.pdf` | El desistimiento por escrito de la persona beneficiaria (HU-6.1) |
| `documentos/aviso_de_fallecimiento.pdf` | El aviso del fallecimiento de la persona titular (HU-6.1) |
| `documentos/solicitud_de_sustitucion.pdf` | La solicitud de la segunda persona beneficiaria para continuar (HU-6.1) |
| `documentos/escrito_de_prorroga.pdf` | La solicitud de prórroga por causa externa de MFS (HU-6.1) |
| `documentos/comprobante_de_reintegro.pdf` | El comprobante del depósito del reintegro (HU-6.2) |
| `documentos/documento_de_sesion_seguimiento.pdf` | El documento de la convocatoria de una sesión de seguimiento del Comité o del CASPEG |
| `poligonos/08_amecameca_dos_parcelas_multipoligono.geojson` | Un predio de dos parcelas (multipolígono, 4 + 3 ha) en Amecameca |
| `poligonos/09_amecameca_utm14n_shapefile.zip` | Un Shapefile en otra proyección (UTM 14N, con su `.prj`), 9 ha en Amecameca |
| `poligonos/LEEME.csv` | Qué debe pasar con cada polígono |
| `generar_datos_prueba.py` | Vuelve a crear los documentos y los polígonos (`python documentacion/3_sprints/sprint_3/datos_prueba/generar_datos_prueba.py`, con el entorno de la Calculadora). Los PDF salen de `sistema/nucleo/documentos_prueba.py`: apariencia real, datos inventados y la marca «DOCUMENTO DE PRUEBA - SIN VALIDEZ» |

Todos los nombres son inventados y los documentos no tienen validez oficial.

**Comprobado el 1 de diciembre de 2026** en el navegador, sobre la demostración recién cargada en una copia aparte del sistema (con las mismas pantallas que usa una persona): los escenarios A a F y la parte de permisos, paso por paso, con las cifras que se citan; los polígonos de H se leyeron con el servicio de carga del sistema y la Calculadora se revisó en el video del sprint 3. Al recorrerlos salieron ocho correcciones del sistema, ya hechas y con sus pruebas (bitácora D-44 y D-45).

## 2. Antes de empezar

1. Levanta el sistema como dice la [Guía de inicio](../../../4_usuarios/GUIA_DE_INICIO.md): desde `sistema/`,
   `docker compose up --build` (en PowerShell, `wsl docker compose up --build`). Para partir de la demostración del día:
   `docker compose down -v` y de nuevo `up --build`. Esta secuencia no necesita ningún script: todo lo trae la demostración.
2. Abre http://localhost:8080/entrar/. Contraseña de todos los usuarios: `Probosque2026`. Para cambiar de unidad: **Salir** y
   entra con el usuario que indica cada paso. El portal de personas beneficiarias está en http://localhost:8080/portal/entrar/.
3. Ten a la mano la carpeta `documentos/` de esta carpeta.

> **Sobre los folios.** Los folios dependen de lo que haya en la base; los escenarios nombran a cada solicitud por su
> **predio** (se busca en la bandeja con «Buscar», con «Todos los míos» si no está entre los pendientes).
>
> **Sobre las fechas.** La demostración deja lo reciente en su punto el día de la carga (D-32). Si repites la secuencia otro
> día, los plazos siguen el reloj real; para tenerla fresca, vuelve a levantar el sistema desde cero (`down -v`).

## 3. Escenarios

Los escenarios usan casos distintos de la demostración y se pueden recorrer en cualquier orden; dentro de cada uno, los
pasos van en orden.

### Escenario A. Envío de comprobaciones: portal y ventanilla (HU-4.1)

Guardabosques de la demostración: *Ejido San Juan* (Amecameca, con cuenta en el portal) y *Ejido San Bartolo* (Valle de
Bravo, entrega en ventanilla). Usuarios: el portal, `del_amecameca` y `del_valle`.

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| A1 | portal: CURP `SARM800101HMCNZR09` | http://localhost:8080/portal/entrar/, CURP y contraseña `Probosque2026`, **Entrar** | «Mis expedientes» con una sola fila: `PEG-2026-AME-0001` (Ejido San Juan, «Ministración pagada»). No ve expedientes de otras personas |
| A2 | portal | Abre el folio | Su situación, el apoyo (4 ministraciones de $6,387.50), sus plazos (el reporte mensual dice «plazo que describen las reglas, desde la firma del contrato»), sus **acuses** con fecha y hora y «Mis envíos a la Delegación»: los reportes de junio a noviembre, cada uno con su acuse y la revisión de la Delegación |
| A3 | portal | En el formulario de envío, **Qué envía**: «Evidencia de que informó a su núcleo agrario»; un documento de `documentos/`; **Enviar a la Delegación** | «Envío registrado: Evidencia de que informó a su núcleo agrario, con el acuse AC-…». Aparece en «Mis envíos» con «portal de personas beneficiarias», la fecha y la hora de hoy y su acuse |
| A4 | `del_amecameca` | **Salir** del portal y entra al sistema. En la bandeja, los paneles **Comprobaciones recibidas por el portal, por revisar** y **Reportes de Guardabosques por revisar** | El primero muestra la evidencia de A3 con la hora del envío (hora del centro de México); el segundo, el reporte de noviembre de `PEG-2026-AME-0001` |
| A5 | `del_amecameca` | **Revisar los reportes**: en «Reportes y acuses de depósito por revisar», **Revisado** y **Registrar la revisión** | «… 2026-11: revisado». En la tabla de noviembre, Ejido San Juan pasa a «Por evaluar» |
| A6 | `del_valle` | *Ejido San Bartolo* (`PEG-2026-VAL-0002`), pestaña **Ejecución**, «Registrar una entrega recibida en ventanilla»: reporte mensual, periodo **Agosto 2026** (el que le faltaba), `documentos/reporte_mensual_guardabosque.pdf` y «Juana Colín Esquivel» en **Quién lo entrega**; **Registrar la entrega con su acuse** | «Reporte mensual de actividades del Guardabosque: entrega registrada con el acuse AC-…». La fila dice «En persona, en la Delegación», quién entrega y quién recibe, la fecha y la hora y que las reglas no dan el día de entrega (R-18): el mismo registro que un envío por el portal |

### Escenario B. Verificación en campo, segunda ministración y conclusión (HU-4.2)

*Plantación La Mesa* (PS, Toluca, verificada con ajuste) y *Manantial Alto* (RHF, Valle de Bravo, verificada completa).
Usuarios: `dir_drff` y `finanzas`.

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| B1 | `dir_drff` | *Plantación La Mesa* (`PS-2026-TOL-0007`), pestaña **Ejecución** | El resultado «Cumple con ajuste de superficie», entregado en plazo y con su acuse: visita del 13/10/2026, **1.8 ha de 2 (90 %)**, sobrevivencia 78 %; la incidencia «Caso fortuito o fuerza mayor» (helada) con el acta que la avala; el plazo de entrega del documento (30 días hábiles desde la fecha límite de conclusión) |
| B2 | `dir_drff` | Pestaña **Pagos**, Ministración 2: **Enviar la solicitud a Administración y Finanzas** | La ministración 2 es de **$2,000.00** («Ajustada a lo verificado (1.8 ha de 2, 90 %)»: lo verificado, $9,000.00, menos los $7,000.00 ya pagados), con sus tres soportes completos (contrato, oficio y verificación). «Solicitud PS-2026-TOL-0007/M2 enviada… (acuse AC-…)» |
| B3 | `dir_drff` | *Manantial Alto* (`RHF-2026-VAL-0007`): pestaña **Ejecución** y luego **Pagos**, **Enviar la solicitud a Administración y Finanzas** de la ministración 2 | Verificado 2 de 2 ha (100 %), sobrevivencia 85 %. La ministración 2 es de **$18,000.00** y queda enviada con su acuse |
| B4 | `finanzas` | El mismo expediente, pestaña **Pagos**: **Aceptar la solicitud**; en «Registrar el pago de la ministración 2», transferencia, referencia `SPEI-PRUEBA-0001` y la fecha de hoy (el importe ya trae $18,000.00); **Registrar el pago** | «Pago de la ministración 2 registrado (acuse AC-…)». El expediente queda «Ministración pagada» |
| B5 | `dir_drff` | Pestaña **Ejecución**: **Dar por concluidas las actividades** | El «Siguiente paso» de arriba ya lo decía («Verificado el cumplimiento y pagadas las ministraciones»). Queda «Actividades concluidas» |

### Escenario C. Evaluación de reportes de Guardabosques con el CASPEG (HU-4.3)

Usuario: `dir_dpf` (Dirección de Protección Forestal).

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| C1 | `dir_dpf` | Menú **Ejecución y verificación › Evaluación de reportes**; periodo **Septiembre 2026**, **Ver el periodo** | Arriba, los supuestos (las reglas no dicen qué meses cubre cada ministración, R-18). En septiembre: Ejido San Juan «Por evaluar» (la Delegación lo revisó con observaciones); Ejido Santa Ana y Ejido San Bartolo **«No entregó · Señalado para el seguimiento (automático)»**. El envío al CASPEG espera a que se evalúe al que falta |
| C2 | `dir_dpf` | En la fila de Ejido San Juan, **Cumple** y **Guardar la evaluación** | «PEG-2026-AME-0001 · Septiembre 2026: cumple» |
| C3 | `dir_dpf` | **Enviar la evaluación de Septiembre 2026 al CASPEG** | «Evaluación de Septiembre 2026 enviada al CASPEG el … con el acuse AC-… (1 cumplen, 0 no cumplen, 2 no entregaron)». En «Evaluaciones enviadas al CASPEG», septiembre queda «Por validar» con cada Guardabosque y su resultado; junio, julio y agosto ya están validados |
| C4 | `dir_dpf` | La tabla «Todos los periodos» | Por Guardabosque y por mes: cumple, no entregó, por evaluar o «el periodo no termina» |

La validación del CASPEG se registra como acuerdo de una sesión de seguimiento del PEG (tipo «Validación de la evaluación de
reportes»), con los pasos de la sesión del escenario D3 y D4.

### Escenario D. Desistimiento, lista de espera y prórroga (HU-6.1)

*Cañada Verde* (RHF, Amecameca, contrato firmado) desiste; en la lista de espera de RHF está *Cerro La Mina*. Usuarios:
`del_amecameca`, `dir_drff` y `comite`.

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| D1 | `del_amecameca` | *Cañada Verde* (`RHF-2026-AME-0006`), pestaña **Seguimiento**: **Solicitud** «Desistimiento por escrito», `documentos/escrito_de_desistimiento.pdf`, el motivo y la casilla **Firma de la persona beneficiaria** (verificada en el escrito); **Registrar con su acuse** | «Registrado: desistimiento por escrito, con el acuse AC-…». La fila muestra quién presenta, la fecha y la hora, el motivo, la firma verificada y el escrito |
| D2 | `dir_drff` | El mismo expediente, **Propuesta** «Baja por desistimiento y liberación del recurso»; **Enviar la propuesta a la Secretaría Técnica** | «Propuesta enviada… con el acuse AC-…». La propuesta dice el **recurso que libera: $90,000.00** |
| D3 | `comite` | Menú **Dictamen y Comité › Sesiones del Comité › Nueva sesión de seguimiento**: Restauración Hidrológico-Forestal 2026, ordinaria, fecha **a 5 días hábiles o más**, lugar y orden del día; **Crear sesión**. Agrega `documentos/documento_de_sesion_seguimiento.pdf` y **Enviar convocatoria a los integrantes** | «Sesión SO-RHF-2026-07 creada…» y «Convocatoria enviada. Acuse AC-…» |
| D4 | `comite` | Menú **Seguimiento y cierre › Lista de espera y sustituciones**, «Propuestas por llevar a sesión»: la sesión y **Registrar el acuerdo del Comité** | Solo se ofrecen las sesiones del día de la propuesta en adelante (la nueva, no las de noviembre). «Acuerdo SO-RHF-2026-07/001 registrado; queda pendiente en la bandeja de Dirección de Restauración y Fomento Forestal…» |
| D5 | `dir_drff` | En la bandeja, **Acuerdos del Comité pendientes de cumplir**: **Marcar cumplido** en SO-RHF-2026-07/001 | «Acuerdo … marcado como cumplido». Cañada Verde queda dada de baja |
| D6 | `dir_drff` | **Lista de espera y sustituciones**, recuadro de RHF | El recurso liberado, cada parte con su origen: la cancelación y el reintegro de Loma del Aire y los $90,000.00 del desistimiento. En la lista de espera, *Cerro La Mina* (`RHF-2026-VAL-0011`, $7,000.00) «Alcanza». **Proponer al Comité la reasignación de $7,000.00**: «Propuesta de reasignación enviada… con el acuse AC-…», en el orden de la lista y sin rebasar lo liberado |
| D7 | `dir_drff` | *Aserradero La Cumbre* (`MFS-2026-TOL-0002`, «Prórroga por causa externa · por resolver»), pestaña **Seguimiento**: «Autorizada con adendum», el plazo nuevo, el adendum (cualquier PDF de esta carpeta) y el motivo; **Resolver la prórroga** | «Prórroga resuelta; la Delegación notifica la resolución». El expediente vuelve a «Actividades en ejecución». La pantalla dice el supuesto: las reglas no dicen quién pide ni quién autoriza la prórroga (R-17) |

### Escenario E. Omisiones, cancelación y reintegro (HU-6.2)

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| E1 | `dir_drff` | *Peña Blanca* (`RHF-2026-TOL-0005`), pestaña **Seguimiento**, **Avisar omisiones**: las omisiones y una fecha límite (por ejemplo, en dos semanas); **Avisar a la Delegación** | «Aviso de omisiones enviado a la Delegación con el acuse AC-…; vence el …». La tabla dice «fijado por el área» (las reglas no dan días), «en plazo» y «por notificar en la Delegación». El expediente pasa a «Omisiones por subsanar» |
| E2 | `dir_drff` | Escribe cómo se subsanaron y **Dar por subsanadas** | «Omisiones subsanadas; el expediente sigue su trámite». Vuelve a «Contrato firmado · en ejecución» |
| E3 | `juridica` | *Loma del Aire* (`RHF-2026-AME-0009`), pestaña **Seguimiento** (el caso completo de la demostración) | El aviso de omisión **vencido** (19/11/2026); la propuesta de cancelación con su acuerdo cumplido; la inscripción en el **Listado de Personas Beneficiarias Incumplidas** (Rosa Robles Díaz, con su acuerdo; se ve aunque el expediente ya tenga el ejercicio cerrado); el **requerimiento de devolución** por $3,500.00 de planta no establecida (500 × $7.00) a la cuenta PROBOSQUE · CUENTA-DEMO-RHF, «Depósito comprobado» |
| E4 | `finanzas` | Menú **Seguimiento y cierre › Incumplimientos y reintegros** | Las cuentas para reintegros de CC, PS, RHF y PSAHEM y el formulario para registrar otra |

Lo que vence sin subsanarse lo señala la revisión diaria de plazos (servicio `plazos`), sin cambiar nada hasta que una
persona lo confirma; en la demostración, el aviso de Loma del Aire.

### Escenario F. Cierre del ejercicio, padrón e informe anual (HU-6.3)

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| F1 | `dir_drff` | Menú **Seguimiento y cierre › Cierre del ejercicio**; **Ver resultados finales** de Capturando Carbono | «Para cerrar el ejercicio» con lo que falta; los totales (aprobado $68,000.00, pagado $8,000.00, **recurso liberado $10,000.00** = reasignado $9,000.00 + por reasignar $1,000.00; lo liberó una baja antes de firmar, que no es persona beneficiaria); una fila por persona beneficiaria con aprobado, verificado, pagado, reintegrado y liberado. *Predio La Ciénega* (`CC-2026-AME-0013`): «Actividades concluidas · Lista para cerrar» |
| F2 | `dir_drff` | **Cerrar el expediente que ya cuadra** | «1 expediente(s) cerrado(s) con sus resultados finales» |
| F3 | `dir_drff` | **Publicar el padrón** y **Enviar el informe anual al Comité** | «Padrón publicado (acuse AC-…)» e «Informe anual enviado al Comité (acuse AC-…)», con la fecha y la hora |
| F4 | `comite` | La misma página, **Registrar la recepción** con la sesión SO-CC-2026-02 | Solo se ofrecen las sesiones del programa desde el día del envío. «Recepción del informe registrada con su fecha y su hora»; «Para cerrar el ejercicio» marca «Hecho» en padrón, informe y recepción |
| F5 | sin iniciar sesión | **Salir**; en la entrada, **Consulte el padrón** (http://localhost:8080/padron/) | Los padrones publicados (CC, PEG y RHF), cada uno con su CSV. En el de RHF cada baja dice su motivo: Cañada Verde «Baja de la Lista de Personas Beneficiarias (desistimiento de la persona beneficiaria)» si se hizo el escenario D, y Loma del Aire «Baja por cancelación del apoyo». Nunca CURP, domicilio ni cuentas |

### Escenario G. Calculadora forestal: uso del suelo de lo perdido y especies (HU-7.4 y HU-7.5)

Sin cuenta: http://localhost:8080/calculadora/ (también el enlace **Calculadora forestal** de la entrada o del menú).

| # | Dónde | Qué debe pasar |
| --- | --- | --- |
| G1 | **Hasta** 2025, **Desde** 2024 (modo «Comparar años»), sección **A qué uso pasó el terreno perdido** | Estado de México: 6,080 ha de otras pérdidas; Agrícola 1,195 ha (19.6 %), Pecuario 3,124 ha (51.4 %), Urbano 272 ha (4.5 %), Otro uso 1,490 ha (24.5 %), Sin dato 0 ha |
| G2 | El recuadro de la estimación, debajo del título | «Es una estimación…»: clasificación de imágenes Sentinel-2 de 2025 entrenada con las zonas no forestales de la Serie VII (INEGI, 2021); exactitud global 54.6 % (kappa 0.39, 7,471 muestras de prueba) |
| G3 | **Años y fuente** | 2024: «sin dato (año base: no hay pérdida que clasificar)»; 2025: Sentinel-2 clasificado con la Serie VII (INEGI, 2021), 54.6 %. Un año sin clasificación nunca se muestra como cero |
| G4 | En el mapa, la capa **Destino de la pérdida** | Los píxeles de pérdida coloreados por uso (agrícola, pecuario, urbano, otro); con un municipio elegido, sus propias cifras |
| G5 | Capa **Inventario forestal** | Municipios del Estado: 55 con registros, 20 con conglomerado sin arbolado y 50 sin conglomerado del INFyS 2015–2020 |
| G6 | **Buscar** «Luvianos» | «Especies registradas en el inventario · Luvianos»: 727 árboles registrados en 12 conglomerados (años de campo 2015, 2016, 2018 y 2019); 47 especies, la primera *Quercus obtusata* (Encino, Fagaceae, 41 árboles); la nota de la fuente (INFyS 2015–2020, CONAFOR; muestreo en malla de 5 km) |
| G7 | **Buscar** «Acolman» | «Sin registros en el inventario»: ningún conglomerado cayó en el municipio; no significa que no tenga bosque |

### Escenario H. Polígonos difíciles (G-04)

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| H1 | `del_amecameca` | *Los Ocotes* (`CC-2026-AME-0001`), pestaña **Ubicación**: elige `poligonos/08_amecameca_dos_parcelas_multipoligono.geojson` | La vista previa dibuja las dos parcelas en el mapa antes de guardar; al guardar, un solo polígono del predio de **7.00 ha**, «Dentro del municipio» |
| H2 | `del_amecameca` | Cambia el polígono por `poligonos/09_amecameca_utm14n_shapefile.zip`, con su motivo | El Shapefile en UTM 14N se reproyecta solo: **9.00 ha**, «Dentro del municipio»; el historial conserva el anterior |

Los demás casos (KML, Shapefile en geográficas, geometría inválida, a caballo del límite y traslape) están en la
[secuencia del sprint 1](../../sprint_1/datos_prueba/SECUENCIA_DE_PRUEBA.md) con `../../sprint_1/datos_prueba/poligonos/`.

### Escenario I. Permisos y trazabilidad

| # | Entra como | Qué hace | Qué debe pasar |
| --- | --- | --- | --- |
| I1 | portal | Escribe en el navegador `/portal/expediente/PEG-2026-VAL-0002/` (un Guardabosque ajeno) | «No encontrado»: solo ve sus expedientes |
| I2 | `del_toluca` | Abre `/recepcion/expediente/RHF-2026-AME-0006/` (de Amecameca) | «No encontrado»: cada Delegación ve solo lo suyo |
| I3 | `del_toluca` y `del_amecameca` | `/seguimiento/cierre/1/` y `/dictamen/sesiones/nueva/` | «Acceso no permitido»: el cierre es del área responsable y las sesiones, de la Secretaría Técnica |
| I4 | `finanzas` | `/ejecucion/reportes/` | «Acceso no permitido»: los reportes los revisa la Delegación y los evalúa la Dirección de Protección Forestal |
| I5 | `dir_drff` | Pestaña **Trazabilidad** de *Plantación La Mesa*, *Cañada Verde* o *Peña Blanca*; filtra por registro (Verificación, Comprobación, Solicitud, Propuesta, Aviso de omisión…) | Cada alta y cambio con usuario y unidad, fecha y hora, y los campos que cambiaron (antes → después), también los de M4 y M6 |

## 4. Si algo no sale como dice la tabla

Anota el escenario y el paso, el usuario, el folio y lo que viste. Revisa la pestaña **Bitácora** del expediente y, si hubo un
error de la página, `docker compose logs web`. Para volver a empezar: `docker compose down -v` y `docker compose up --build`.
