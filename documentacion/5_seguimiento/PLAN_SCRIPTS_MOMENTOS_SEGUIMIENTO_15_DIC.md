# Plan del 15-dic · Seguimiento de los scripts por momento (W-80)

Pedido de Omar (máquina 2), 15-dic. Base: `ecd77dc` en `mejoras-interfaz-procesos`, con [W-78](PLAN_SCRIPTS_MOMENTOS_15_DIC.md)
(partes 1 y 2) ya integrado. Este plan no repite W-78: recoge lo que siguió fallando al validarlo en los seis programas con
la base en cero. Hay dos partes, que se pueden trabajar a la vez en dos máquinas.

## 1. Cómo se validó

- Base nueva sin solicitudes (`DEMO_ESCENARIO=por_programa`, `docker compose down -v` y `up --build`).
- `escenario_prueba cargar --inicio` (cinco casos por programa) y después `scripts_prueba/correr.sh "avanzar --hasta X"`
  etapa por etapa, de `visita` a `cerrada`. Tras cada etapa se revisó, por expediente, el estado, los dictámenes, las
  notificaciones sin fecha, las ministraciones, los envíos, las verificaciones, los vales y los documentos de cada carpeta
  del Expediente digital.
- **Usar una base aislada.** En la primera corrida, sobre la base `probosque` del sistema levantado, otro proceso llevó
  los expedientes hasta el cierre entre las 18:50 y las 18:52, mientras se corrían la firma y la planta. Por eso parecía
  que «firmada» y «planta» pagaban y cerraban. La corrida válida se hizo en un proyecto Compose aparte
  (`COMPOSE_PROJECT_NAME=fepi_momentos`, solo `bd` y `web`, sin puerto publicado). Ahí nadie más escribe.

**Resultado de la corrida aislada.** Los momentos se respetan en las 12 etapas. La firma no paga, la planta solo entrega
y surte el vale, «pagada» no registra verificación ni cierre, y cada etapa deja sus documentos en su carpeta. Los dictámenes
técnico y jurídico quedan llenos, con su PDF, en los 30 casos. PS cierra sus cinco casos con la carpeta 07 completa:
entrega, acuse, formato de verificación y resultado. Lo que falta se resume en la tabla.

| # | Hallazgo | Evidencia | Parte |
| --- | --- | --- | --- |
| H-7 | Dos casos de MFS (caso 3 y caso 5) se quedan en «Solicitud recibida» desde la visita, sin visita, validación, dictámenes ni lo demás. Ninguna etapa los mueve | En todas las etapas sale `MultipleObjectsReturned: get() returned more than one Persona`. Hay dos `Persona` con `tipo="prestador"` y el mismo RFN (`RFN-L4-PM-V1-0288-2022`). `recepcion/servicios.py` (líneas 1367 y 1763) y `recepcion/views.py:1132` usan `Persona.objects.get_or_create(rfn=…, tipo="prestador")` sin restricción de unicidad. Cuando dos procesos lo corren a la vez (los scripts corren un proceso por programa), los dos crean la persona, y a partir de ahí cada `get_or_create` falla. Es un error del sistema, no solo del escenario: dos capturas simultáneas en pantalla dejan el mismo duplicado | 1 |
| H-8 | La notificación del aviso de pago nunca se registra y el expediente cierra igual | 48 notificaciones de tipo `pago` sin `notificada_en` en los seis programas (CC 8, MFS 6, PS 10, RHF 10, PSA 9 y PEG 5). Hay expedientes en «Ejercicio cerrado» con avisos de pago sin notificar. El escenario no las entrega (`_notificar` solo atiende `resultados` y `cita_firma`) y el cierre no las revisa. Es el mismo caso que reportó Omar («se puede continuar sin registrar la fecha de notificación»), en una notificación que W-78 no cubrió | 1 |
| H-9 | PSAHEM: a veces no se remite a la Fiduciaria y el caso no cierra | `La remisión no puede ser anterior al envío de la solicitud.` (`pagos/pagos.py:266`) en uno o dos casos por corrida. Cambia de un caso a otro: en la primera corrida cerraron los cinco. `remitir_a_fiduciaria` compara `timezone.now()` con `enviada_en` con microsegundos. Si el reloj de WSL retrocede (M-68) o el envío quedó al mismo segundo, falla. W-77 resolvió lo mismo en la notificación con `max(cuando, enviada_en)` | 2 |
| H-10 | PEG sigue sin cerrar en la base real: los cinco casos se quedan en la 1.ª ministración | El cierre ya explica el motivo (P-197): «el contrato se firmó en 2026-12 y el periodo del ejercicio solo alcanza hasta la ministración 1». La prueba `test_w77_p2_2_peg_cinco_casos_cierran_con_vigencia_de_pruebas` pasa porque firma con el reloj en junio. Los `.bat` firman en la fecha real (15-dic), así que, aun con `VIGENCIA_PRUEBAS=1` y `PILOTO_SIN_FECHAS=1`, el escenario no puede llegar a cuatro depósitos | 2 |

## 2. Regla común

- Sigue vigente la matriz de momentos de W-78 (`test_nucleo_escenario_momentos.py` y `test_nucleo_escenario_cierre.py`).
  Cada parte agrega sus casos a esos archivos. No crea otra matriz.
- Toda validación manual o con scripts se hace en una base aislada (sección 1) o avisando en el tablero, para que otro
  proceso no avance la misma base.

## 3. Parte 1 · Prestador duplicado y aviso de pago (H-7 y H-8)

**Archivos** (reservar en el tablero): `sistema/recepcion/servicios.py` (solo las dos búsquedas de prestador),
`sistema/recepcion/views.py` (solo la de la línea 1132), y una migración en `sistema/nucleo/migrations/` si se agrega la
restricción. También `sistema/nucleo/escenario.py`, solo en `_notificar` y `_pago`, y `sistema/pruebas/test_nucleo_escenario_momentos.py`
y `test_hu_1_3*.py`.

1. **P1.1 · Un prestador por RFN (H-7).** Sustituir el `get_or_create` por una función común (por ejemplo
   `recepcion.servicios.prestador_de(tecnico)`) que tome el primero existente y, si no hay, lo cree dentro de
   `transaction.atomic`. Valorar una `UniqueConstraint(fields=["tipo", "rfn"], condition=Q(tipo="prestador") & ~Q(rfn=""))`
   en `Persona`: necesita una migración de datos que una los duplicados existentes y reapunte sus referencias. Si se agrega,
   regenerar `modelo_datos.md` y la persistencia (AGENTS.md, sección 6.4). Prueba: dos procesos (o dos hilos con
   `transaction`) piden el mismo prestador y queda una sola persona. Con un duplicado ya existente, la visita de MFS se
   cierra sin error.
2. **P1.2 · El aviso de pago se notifica con fecha (H-8).** En el escenario, la etapa `pagada` registra la entrega de cada
   notificación `pago` con su fecha (como `_notificar`). La etapa `cerrada` registra las de las ministraciones siguientes.
   **Por decidir con Joshua:** si el cierre del expediente (`seguimiento/cierre.py`) debe exigir que todos los avisos de pago
   estén notificados, o solo mostrarlo como aviso (igual que `recepcion_pago_pendiente` en `datos/seguimiento.json`). No se
   cambia el cierre sin esa decisión.
3. **P1.3 · Matriz.** En `test_nucleo_escenario_momentos.py`, después de «pagada», ninguna notificación de pago queda sin
   fecha. Los cinco casos de MFS llegan a «dictaminada» aunque exista un prestador duplicado.

**Listo cuando** los cinco casos de MFS recorren todas las etapas en la corrida aislada y, en los seis programas, no queda
ninguna notificación sin fecha en un expediente que pasó la etapa en que se entrega.

## 4. Parte 2 · Remisión de PSAHEM y cierre de PEG (H-9 y H-10)

**Archivos** (reservar en el tablero): `sistema/pagos/pagos.py` (solo la comparación de `remitir_a_fiduciaria` y la de
`registrar_pago` en la línea 193, si tiene el mismo problema), y `sistema/nucleo/escenario.py`, solo en `_firma`, `_ministrar` y
`_cerrar_peg`. También `sistema/pruebas/test_nucleo_escenario_cierre.py`, `test_hu_5_2.py` y `documentacion/4_usuarios/GUIA_DE_LOS_SCRIPTS.md`.

1. **P2.1 · Remisión al segundo (H-9).** Comparar al segundo (`enviada_en.replace(microsecond=0)`), como en W-77, y
   registrar `max(ahora, enviada_en)`. Prueba de regresión con `reloj.en` en el mismo segundo del envío y con un retroceso de
   un segundo. Revisar si `registrar_pago` (`pagos.py:193`) tiene el mismo problema.
2. **P2.2 · PEG cierra con los `.bat` (H-10).** **Por decidir con Joshua** una de estas dos opciones (recomendada, la a):
   - a) **Calendario de demostración para PEG.** Con `VIGENCIA_PRUEBAS=1`, el escenario firma los casos de PEG en la fecha
     del calendario C3 (`demo_calendario`, junio), como ya hace la prueba de la parte 2. Para que las fechas sigan en orden,
     el registro y el dictamen de esos casos también se ubican en ese calendario (marzo y abril), y no tres días antes de
     hoy. La guía de los scripts lo explica.
   - b) **Reparto para firmas tardías.** Se define cómo se reparten los cuatro grupos cuando quedan menos de doce meses (D-166
     lo deja a PROBOSQUE). Es una decisión del cliente, no de la demostración.
   Sin decisión, el cierre sigue explicando por qué se detiene (P-197) y la guía de los scripts lo dice.
3. **P2.3 · Matriz.** En `test_nucleo_escenario_cierre.py`, los cinco casos de PSAHEM cierran en tres corridas seguidas.
   Con la opción a), los cinco casos de PEG llegan a «Ejercicio cerrado» desde `cargar --inicio` sin mover el reloj en la
   prueba.

**Listo cuando** la corrida aislada termina con los 30 casos en «Ejercicio cerrado», o PEG detenido con su motivo si se
elige b) y PROBOSQUE no ha respondido.

## 5. Cómo se juntan

- Las dos partes editan funciones distintas de `nucleo/escenario.py`: cada una hace `git pull --rebase` antes de su commit.
- Pruebas (AGENTS.md, sección 4): `python herramientas/pruebas_afectadas.py --base $base --explicar` y `--base $base` al
  cerrar cada parte. La que termine segunda repite la corrida aislada de la sección 1 de `cargar --inicio` a `cerrada` y
  deja el resumen por etapa en la bitácora.
- Documentar al cerrar: bitácora (P-198 a P-201 pasan a «Hecho»), `AVANCE.md`, `GUIA_DE_LOS_SCRIPTS.md` y el manual si
  cambia lo que exige el cierre.
