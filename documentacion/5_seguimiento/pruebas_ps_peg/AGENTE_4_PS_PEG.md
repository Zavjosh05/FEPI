# Primer acceso y pagos en PS y PEG

Agente 4 · [Plan W-69](../PLAN_PRUEBAS_PS_PEG.pdf) · 14 de diciembre de 2026 · Base integrada `402dd9b`

**La firma del contrato habilita el acceso.** En ambos programas se pudo definir la contraseña con el código del
acuse descargado en PDF. La misma contraseña siguió funcionando tras cada pago. La publicación de resultados
precede a la firma. El acuse de acceso se distingue del acuse de notificación y de los comprobantes de pago.

## Cómo repetir la comprobación

1. Usar una base de prueba y un folio ficticio por programa. Seguir la
   [guía de los scripts](../../4_usuarios/GUIA_DE_LOS_SCRIPTS.md) hasta tener el contrato en la Delegación.
   Elegir una modalidad de PS con dos ministraciones y usar el ciclo anual de PEG fuera del piloto.
2. Como Delegación, registrar la firma y descargar en **Documentos y acuses** el documento **Acceso al portal
   de personas beneficiarias**. Entregarlo en persona. En PEG corresponde a quien funge como Guardabosque.
3. En otra sesión, abrir `/portal/entrar/` y elegir **Primer acceso**. Escribir la CURP del acuse y el código
   de primer acceso. Definir una contraseña y repetirla. Comprobar que aparezca el folio en **Mis expedientes**.
4. Salir y entrar con la contraseña después de cada pago. Las fechas siguientes son datos de prueba del reloj
   simulado, no plazos oficiales. Cada pago requiere completar los soportes y las revisiones correspondientes.

| Programa | Firma | Fechas de pago probadas | Comprobación entre pagos |
| --- | --- | --- | --- |
| PS | 3 de agosto de 2026 | 5 de agosto y 19 de octubre de 2026 | Aviso de término y verificación de la plantación |
| PEG | 16 de junio de 2026 | 20 de julio, 21 de septiembre y 20 de noviembre de 2026, 20 de enero de 2027 | Reportes, revisión, evaluación y validación de cada periodo |

## Resultados por caso

| Casos | PS | PEG | Evidencia comprobada |
| --- | --- | --- | --- |
| C01–C03 | Cumple | Cumple | Al firmar se crea el acuse. Se leyó el código del PDF y se activó la cuenta sin el guion. |
| C04–C06 | Cumple | Cumple | Se rechaza una confirmación distinta. La contraseña permite entrar y el código queda consumido. Dos envíos simultáneos producen una sola activación. |
| C07–C09 | Cumple | Cumple | Se rechazan códigos incorrectos, ajenos y de consulta. No se puede abrir un expediente ajeno ni obtener el acuse de acceso por el portal. |
| C10–C11 | 2 pagos | 4 pagos | Tras cada pago se comprobó el mismo acuse, el rechazo del código usado, el ingreso con la contraseña y la consulta del expediente. |
| C12 | Cumple | Cumple | La reimpresión conserva el código original y la activación. |
| C13 | Cumple | Cumple | Un segundo expediente se suma a la cuenta activa sin pedir otra contraseña. Se probaron ambos órdenes de firma. |
| C14 | Vía parcial | Vía parcial | Con el último acuse sin usar se puede activar la cuenta. El folio y el código de consulta solo permiten leer. Falta un procedimiento de restablecimiento de contraseña. |

## Cambios y evidencias

El acuse daba instrucciones de activación incluso para cuentas ya activas o sin CURP válida. Ahora indica qué se
puede hacer según los códigos emitidos. La activación y la emisión para un titular existente se coordinan en la
base de datos para evitar que dos envíos consuman el mismo código. El evento de alta omite nombre y CURP.
Se conservó la mejora P-169 para códigos copiados del PDF.

- [Ayuda si se perdió el acuse o la contraseña](capturas_agente_4/01_ayuda_portal.png)
- [Aviso al introducir el código de consulta en Primer acceso](capturas_agente_4/02_distinguir_codigos.png)

En la revisión final pasaron 12 pruebas con Django y 2 con Chromium en Windows, PostgreSQL 17 y PostGIS.
El PDF de cada programa se generó con WeasyPrint. Las pruebas de pagos usan servicios y cliente HTTP.
Los dos recorridos de navegador cubren la ayuda, el aviso y la activación. La prueba de concurrencia usa dos
conexiones independientes. Para repetir solo esta selección desde `sistema/` en el entorno de pruebas del proyecto:

```sh
python -m pytest -q pruebas/test_portal_ps_peg.py pruebas/test_portal_pagos.py pruebas/e2e/test_portal_ps_peg_acceso.py
```

**Decisión pendiente de PROBOSQUE.** Definir quién comprueba la identidad y autoriza recuperar una cuenta
activa si se perdió la contraseña. La reimpresión no la modifica. También sigue pendiente el cambio de
representación de D-158. El escenario de sustitución de PEG corresponde a la parte 3.
