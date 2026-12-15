# W-69 · Parte 3 (Agente 3): Guardabosques (PEG)

Ciclo anual de PEG fuera del modo piloto: registro, faltantes, selección por núcleo, reportes mensuales, validación por
Delegación, Dirección de Protección Forestal y CASPEG, cuatro ministraciones, cierre, baja y sustitución.

## Origen y cierre

- Iniciada en la máquina 2 sobre `5750dc6` e interrumpida por límite de uso (M-72). Los borradores quedaron en
  `origin/w69-parte3-peg-sin-verificar` (`68ff377`), sin correr.
- Retomada y terminada en la máquina 1 el 14-dic-2026 sobre `c2bc50f`, que ya incluye las partes 2 (PS) y 4 (portal).
  La rama se unió sin conflictos con la parte 2, aunque las dos tocan `recepcion/servicios.py` y
  `ejecucion/comprobaciones.py`.

## Pruebas

Cuatro archivos nuevos de pruebas rápidas, con 23 casos: 22 pasan y 1 queda como pendiente declarado (`xfail`).

| Archivo | Qué comprueba |
|---|---|
| `test_peg_etapas_1_4.py` | Los faltantes en ventanilla de PEG no tienen plazo de 5 días hábiles (las reglas no lo dan); los demás programas lo conservan. |
| `test_peg_reportes_plazos.py` | El límite del reporte en hora del centro, que un mes no se entregue antes de empezar, el día inhábil que recorre el límite, la corrección fuera de plazo que conserva la primera entrega, el periodo enviado al CASPEG y el orden de los pasos de la validación por rol. |
| `test_peg_pagos_cierre.py` | Los montos de las cuatro ministraciones, el bloqueo con un periodo pendiente, los tres soportes de la solicitud, que solo la Dirección de Protección Forestal envía la solicitud, la conciliación del cierre y que la cuenta del portal se conserva después de cada pago. |
| `test_peg_continuidad.py` | Otra persona del mismo núcleo en la ventanilla (M-48), el reingreso tras la baja con acuerdo del CASPEG (A10), una segunda sesión del Comité, la reasignación, la baja y sustitución con otra cuenta del portal y lo cobrado que se queda con quien desiste. |

## Correcciones al sistema

| Programa y etapa | Problema | Corrección |
|---|---|---|
| PEG · 01 Registro | El aviso de faltantes ponía 5 días hábiles y advertía del desechamiento, aunque las reglas de PEG no dan plazo (8.1.1.2 b, fr. XII). | `recepcion/servicios.py` y `views.py`: sin plazo en las reglas no hay fecha límite y el aviso no amenaza con desechar. |
| PEG · 05 Reportes | Un reporte tardío de un mes cuya evaluación ya se había enviado al CASPEG se aceptaba y quedaba en la bandeja de la Delegación sin poder revisarse. | `ejecucion/comprobaciones.py` y `obligaciones.py`: ese mes ya no recibe ni corrige reportes. |
| PEG · 05 Reportes | El portal seguía ofreciendo ese mes para enviar, aunque al enviarlo se rechazaba. | `ejecucion/vistas/portal.py`: el mes ya no aparece entre los que se pueden enviar. |
| PEG · 06 Validación | La Delegación no veía si un reporte llegó en plazo. | `ejecucion/templates/ejecucion/reportes/pagina.html`: distintivo «En plazo» o «Fuera de plazo». |

## Ajustes a las pruebas al verificarlas

- El mismo núcleo se reconoce por su clave del RAN. La ayuda que registra a dos personas del mismo ejido no la ponía.
- Quién queda seleccionada la decide el puntaje (8.1.2). La segunda persona sumaba más por ser mujer, y la prueba suponía
  que ganaba la primera. Ahora la prueba fija el puntaje de las dos.
- La CURP de la segunda persona tenía mal el dígito verificador y no coincidía con su fecha de nacimiento.
- Un reenvío sin clave de formulario es un doble clic: el sistema devuelve el mismo folio. Cada intento nuevo en la
  ventanilla lleva ahora su propia clave, como un formulario recién abierto.

## Pendiente para PROBOSQUE

- **Monto de quien sustituye después de un pago.** Quien entra desde la lista de espera recibe el monto anual completo
  ($25,550), pero lo liberado después de una ministración pagada es menor ($19,162.50), así que la sustitución no alcanza.
  Las reglas (10.1 fr. XXI y 10.2) dicen «a partir de su incorporación». La prueba queda como `xfail` hasta que se defina.

## Lo que no cubre esta parte

- No se agregaron recorridos de navegador nuevos para las etapas 01 a 08 ni para la baja y la sustitución. Se corrieron
  los recorridos de PEG que ya existían (ver la batería de abajo).
