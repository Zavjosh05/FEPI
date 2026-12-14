# Mejoras a la bandeja · 14-dic-2026

Observación del profesor: la bandeja debe ser intuitiva y fácil de usar, y de un vistazo debe decir en qué etapa y en
qué programa está cada expediente. Con base en ella se presentaron propuestas y maquetas a Joshua, quien eligió las de
este documento el 14-dic. Aún no se implementa ninguna. Bitácora: W-68 y P-160 a P-164.

## Lo que hay hoy

La bandeja es una sola tabla (`nucleo/templates/nucleo/_tabla_bandeja.html`) con estas columnas:

- folio;
- predio y municipio;
- solicitante;
- chip con la clave del programa;
- «situación»: grupo de tarea, tarea actual y estado;
- responsable;
- fecha de recepción.

Tiene tres problemas para lo que pide el profesor:

- **La etapa no se ve.** Solo aparece el nombre del estado («Contrato en Delegación», «Ministración solicitada»). Hay
  que conocer el flujo para saber si el expediente va en contrato o en pagos. El sistema ya calcula las seis etapas
  (`nucleo/etapas.py`: Recepción, Dictamen, Contrato, Pagos, Ejecución y Cierre), pero solo las dibuja dentro del
  expediente.
- **El programa se ve poco.** Es un chip de tres letras en la quinta columna, que se oculta en pantallas angostas. La
  barra de color de la orilla casi no se distingue, y los colores de PEG y MFS se parecen.
- **Los programas van mezclados.** Una Delegación con varios programas los ve todos en la misma lista, ordenados por
  plazo.

## Propuestas aceptadas

| Clave | Mejora | Bitácora |
| --- | --- | --- |
| MB-01 | Una pestaña por programa, más la pestaña «Todos» | P-160 |
| MB-02 | Riel de seis etapas en cada expediente | P-161 |
| MB-03 | Encabezado del programa con cuántos expedientes hay en cada etapa | P-162 |
| MB-04 | Columna «Qué sigue», con el plazo | P-163 |
| MB-05 | Expedientes de cada programa ordenados por etapa | P-164 |

### MB-01 · Pestañas por programa y «Todos»

- Arriba de la lista, una pestaña por programa con su clave y su color. Al pasar el cursor se ve el nombre completo.
- Cada pestaña muestra cuántos expedientes tiene **por atender** la unidad. Los que esperan a otra unidad no se
  cuentan. Una pestaña sin pendientes se ve, pero sin número.
- **«Todos»**, al final, junta los programas para quien quiere ver lo urgente de una vez, por ejemplo los plazos
  vencidos. Conserva el orden de hoy, el más próximo a vencer primero (HU-8.5), y el chip del programa en cada renglón.
- Cada unidad ve solo los programas que le tocan:
  - una Delegación, los que atiende;
  - una Dirección de un solo programa, directamente su bandeja, sin pestañas ni «Todos»;
  - las unidades que atienden todos los programas (Secretaría Técnica, Unidad Jurídica, Administración y Finanzas,
    Fiduciaria), las seis.
- Los filtros de hoy (buscar, estado, municipio, plazo, prioridad, responsable) siguen dentro de cada pestaña. «Por
  atender» y «Todos los míos» también.
- Los avisos y tareas de abajo se filtran por el programa abierto. En «Todos» salen todos.
- Las tarjetas de arriba (en mi etapa, plazos vencidos y por vencer, avisos) cuentan lo del programa abierto.
- La pestaña elegida va en la dirección de la página (`?programa=PS`), para que «Tomar», asignar y volver del
  expediente regresen a la misma pestaña.
- **Pestaña inicial (propuesta, por confirmar):** la última que usó la persona. La primera vez, la del programa con
  más pendientes.

### MB-02 · Riel de etapas en cada renglón

- Es una barra de seis tramos, igual a la del encabezado del expediente, que se calcula con `riel_etapas()`.
- El color dice cómo va:
  - verde: etapas hechas y la etapa en curso;
  - ámbar: en espera o en corrección (faltantes, lista de espera, omisiones por subsanar, prórroga);
  - rojo: detenida (desechada, no factible, baja, cancelada).
- Debajo del riel va el nombre de la etapa en negritas y luego el estado: «**Contrato** · Contrato en Delegación».
- El color no va solo: siempre se lee el nombre de la etapa, para quien no distingue colores.
- Una leyenda corta bajo la lista explica los tres colores.

### MB-03 · Encabezado del programa con el conteo por etapa

- Al abrir una pestaña, el encabezado toma el color del programa y su nombre completo («PS · Plantaciones
  Sustentables»), con cuántos expedientes hay por atender y en total.
- Debajo, seis cuadros, uno por etapa, con su conteo. Pulsar uno filtra la lista a esa etapa; pulsarlo otra vez quita
  el filtro. Una etapa sin expedientes se ve atenuada.
- En «Todos», los cuadros suman los programas.

### MB-04 · Columna «Qué sigue»

- Dice en lenguaje llano la siguiente acción: «Realizar la visita técnica», «Recabar firma del contrato».
- Cuando le toca a otra unidad, dice cuál: «Lo atiende la Dirección», «Lo atiende Administración».
- Si hay plazo, va debajo con su color: «vence en 2 días» en ámbar, «vencido hace 1 día» en rojo.
- Junta lo que hoy está repartido entre la «situación», el grupo de tarea y las tarjetas de plazo. El texto sale de
  la tarea actual que ya calcula `nucleo/tareas.py`.
- El solicitante y la fecha de recepción pasan a la segunda línea, junto al predio, para que la tabla quepa en el
  celular sin ocultar el programa ni la etapa.

### MB-05 · Orden por etapa en cada programa

- En la pestaña de un programa, los expedientes se ordenan por etapa, en el orden del trámite: Recepción, Dictamen,
  Contrato, Pagos, Ejecución y Cierre.
- Dentro de cada etapa, por el orden del estado en el flujo (`estado__orden`); después, el plazo más próximo; al
  final, la fecha de recepción.
- La lista lleva un separador por etapa con su conteo («Contrato · 3»), para que se vea dónde empieza cada una.
- El selector de orden se conserva (más recientes, más antiguos, prioridad, plazo). Si la persona elige otro, se
  quitan los separadores.
- «Todos» se ordena por plazo, como hoy (MB-01).
- Ojo: el orden actual «por etapa» usa solo `estado__orden`. Un estado alterno, como faltantes, podría quedar fuera
  de su etapa. Hay que ordenar primero por el número de etapa del riel y después por el estado.

## Propuestas que no se eligieron

- **Cuadro de programas por etapa** arriba de una sola lista: las pestañas lo sustituyen, con el conteo por etapa
  dentro de cada programa (MB-03).
- **Vista de tablero** (seis columnas por etapa con tarjetas): ocupa mucha pantalla y funciona mal con muchos
  expedientes o en el celular. Queda descartada por ahora.

## Por decidir

- La pestaña inicial (MB-01).
- La paleta de los seis programas: hoy PEG y MFS se parecen. Hay que elegir seis colores que se distingan entre sí y
  con buen contraste en el chip, la pestaña y el encabezado. Las maquetas usaron colores provisionales.

## Siguiente paso

- Implementar después de cerrar U48 y D-156, reservando en el tablero las rutas de la bandeja:
  - `nucleo/templates/nucleo/bandeja.html` y `_tabla_bandeja.html`;
  - la vista de la bandeja en `nucleo/views.py`;
  - `nucleo/tareas.py`;
  - `estaticos/css/probosque.css`.
- Hay que actualizar las pruebas de la bandeja (HU-8.4, HU-8.5 y los recorridos por puesto) y sus capturas, y la
  sección «La bandeja» del manual de usuario.
