# Informe de pruebas manuales y correcciones · Parte 2: Plantaciones Sustentables (PS)

- **Plan de trabajo:** `W-69` ([PLAN_PRUEBAS_PS_PEG.pdf](PLAN_PRUEBAS_PS_PEG.pdf), páginas 3, 7 y 8)
- **Responsable:** Parte 2 (Agente 2 · Plantaciones Sustentables) — `Agente 2026-12-14 18:08 (máquina 2, Omar)`
- **Rama:** `mejoras-interfaz-procesos`
- **Commit base:** `5750dc6` (entorno aislado `fepi_impacto_2`, `BD_NOMBRE=probosque_impacto_2`)
- **Fecha:** 14 de diciembre de 2026
- **Alcance de verificación:** por indicación explícita del usuario se ejecutaron las pruebas mínimas y necesarias sobre PS y los módulos tocados (166/166 en verde, sin migraciones nuevas). La batería completa queda para la fase de integración conjunta (Agente 1 / `U48`).

---

## 1. Resumen ejecutivo

Se analizaron y verificaron en interfaz y servicios las **ocho etapas completas de Plantaciones Sustentables (PS)**, el control de modalidad (**Concepto I** con 2 ministraciones 70 % / 30 %, **Concepto II** mantenimiento con sobrevivencia mínima 50 % y **Concepto III · Plantaciones Navideñas** sin recurso económico) y los controles de fechas (**vale por vencer**, **vale vencido sin reposición** y **secuencias de fechas inválidas**).

Todos los hallazgos bloqueantes detectados durante el recorrido de PS se corrigieron sin agregar migraciones de base de datos ni tocar las reglas oficiales (`sistema/reglas/PS.json`). Un mismo folio ficticio de PS Concepto I se recorrió de principio a fin en Chromium real (sin editar la base de datos), desde el registro sin polígono inicial hasta el cierre en `ejercicio_cerrado`.

> **Nota normativa sobre la Etapa 07 («aviso e informe»):** conforme a `sistema/reglas/PS.json` (numeral 7.2, criterio 5) y `sistema/datos/ejecucion.json`, las Reglas de Operación de PS no contemplan un «Informe Final de Actividades» separado para la persona beneficiaria; el flujo oficial es **Aviso de término de actividades** (`aviso_termino`, presentado en el portal o en ventanilla) seguido del **Formato de verificación de conclusión de actividades en campo** (`formato_verificacion`, emitido por la Delegación/verificador con superficie y sobrevivencia).

---

## 2. Problemas encontrados, causa raíz y correcciones aplicadas

| ID | Etapa PS | Fecha / condición de reproducción | Problema y causa raíz | Corrección y archivos |
| --- | --- | --- | --- | --- |
| **P-170** | 05 · Vale de planta | 25–30 días naturales tras entrega del vale (`0 <= vence_el - hoy <= 5`) | No existía indicador ni aviso visual de **vale por vencer** en `contrato/` ni en vivero: un vale a punto de vencer mostraba únicamente la insignia verde `Vigente`. | Se agregaron `DIAS_POR_VENCER = 5`, `dias_restantes`, `vale_por_vencer`, `etiqueta_por_vencer` y `por_vencer` en `sistema/contrato/planta.py`, contexto en `sistema/contrato/vistas/planta.py`, y distintivo `[data-prueba="vale-por-vencer"]` más tarjeta `[data-prueba="vales-por-vencer"]` en `sistema/contrato/templates/contrato/planta/{_situacion,lista,vale,vivero}.html` (también visible en `_pestana.html`). |
| **P-171** | 02, 05, 06, 07 · Control de fechas | Cualquier fecha de prueba con secuencias cronológicas invertidas | Varios servicios aceptaban secuencias de fechas inválidas: (a) `emitir_vale` no rechazaba fecha futura ni anterior a la firma del contrato (o publicación si era anticipado); (b) `registrar_salida` validaba vigencia antes que fecha futura (reportando «venció» en vez de «futuras») y permitía backdating sobre un vale ya vencido hoy; `SalidaForm` descartaba errores reales de `fecha_hora`; (c) `asignar_tecnico`, `publicar_en_cola`, `registrar_resultado_visita` y `registrar_poligono` aceptaban fechas anteriores a `fecha_recepcion` (y `dictamen/demo.py:_validada` generaba visitas 5 días antes de recepción); (d) `_limite_faltantes_ventanilla` accedía a `cierre.fecha_fin` sobre un `date`; (e) `registrar_pago` no validaba contra la aceptación de Finanzas ni usaba `localtime(ahora).date()`; (f) `aviso_termino` y `registrar_verificacion` aceptaban fechas anteriores a la firma del contrato. | Validaciones cronológicas añadidas en `sistema/contrato/planta.py`, `sistema/contrato/vistas/planta.py`, `sistema/recepcion/servicios.py`, `sistema/recepcion/campo.py`, `sistema/dictamen/demo.py`, `sistema/pagos/pagos.py`, `sistema/ejecucion/comprobaciones.py` y `sistema/ejecucion/verificacion.py`. |
| **P-172** | 03, 06 · Modalidad Navideñas | Concepto III (`mantenimiento_navidenas`) | (a) Aunque la pestaña `Pagos` ocultaba los formularios (P-168), el servicio `adjuntar_comprobante` no bloqueaba POST directos para modalidades sin ministraciones; (b) la pantalla del dictamen técnico mostraba literalmente `0.5 a None ha` porque `maxima_ha` es `null` en `reglas/PS.json`. | Bloqueo en `sistema/pagos/solicitudes.py` (`adjuntar_comprobante`) y plantilla `sistema/dictamen/templates/dictamen/tecnico/dictaminar.html` mostrando `Desde 0.5 ha (sin tope)`. |
| **P-173** | 08 · Segundo pago y cierre | Devolución de M2 con ajuste proporcional (70 % ≤ verificado < 100 %) | (a) Al devolver Finanzas una solicitud de 2.ª ministración, el expediente regresaba a `contratada`, estado incluido en `SIN_VERIFICACION` de `ejecucion/verificacion.py`: al reenviar M2 se perdía el ajuste proporcional y se cobraba el 30 % completo; (b) `seguimiento/cierre.py:aprobado_ajustado()` devolvía `m.total` en vez de `m.ajuste["total_verificado"]`, ocultando el ajuste en cierre y sin detectar sobrepagos respecto a lo verificado. | Se retiró `"contratada"` de `SIN_VERIFICACION` en `sistema/ejecucion/verificacion.py` y se corrigió `aprobado_ajustado()` en `sistema/seguimiento/cierre.py`. |
| **P-174** | 04, 07 · Acuse y portal PS | Tras firmar contrato y tras revisar el aviso de término | (a) Al firmar contrato, la pestaña `Contrato` no mostraba enlace directo al acuse `alta_portal` ni el mensaje de confirmación lo mencionaba; (b) tras marcar como revisado el aviso de término en la Delegación (`marcar_revisada`), el portal seguía mostrando «Recibido, en revisión» permanentemente porque `_portal.html` solo leía `revision_resultado` (usado en PEG). | Enlace `[data-prueba="acuse-acceso-portal"]` y aviso en `sistema/contrato/vistas/firma.py` y `sistema/contrato/templates/contrato/firma/_pestana.html`; estado `[data-prueba="envio-revisado"]` («Revisado por la Delegación») en `sistema/ejecucion/templates/ejecucion/comprobaciones/_portal.html`. |

---

## 3. Pruebas ejecutadas, resultados y repeticiones

*(Sin datos personales reales, sin CURP reales, sin contraseñas ni códigos de acceso reales. Todas las ejecuciones corrieron en el proyecto Compose aislado `fepi_impacto_2` y `BD_NOMBRE=probosque_impacto_2`.)*

| Tanda | Comando (dentro de `sistema/` en WSL, `-p fepi_impacto_2`) | Primer resultado | Repeticiones | Resultado final |
| --- | --- | --- | --- | --- |
| Línea base previa | `pytest pruebas/test_hu_3_4.py pruebas/test_hu_5_1.py pruebas/test_hu_8_5_tras_firma.py pruebas/test_nucleo_plazos_bordes.py -q` | 94 passed (240.23 s) | — | **94/94 en verde** |
| Migraciones | `python manage.py makemigrations --check --dry-run` | `No changes detected` | — | **Limpio (0 migraciones)** |
| Nueva suite rápida PS (`W-69`) | `pytest -n 4 pruebas/test_ps_plan_w69.py -q` | 1.ª corrida: 3 passed, 10 failed (reveló bug de fecha en `dictamen/demo.py:46`). 2.ª corrida: 10 passed, 3 failed (variable estricta en `_situacion.html` y 2 fixtures). | 3.ª corrida: 13 passed (34.00 s) | **13/13 en verde** |
| Regresión rápida mínima PS | `pytest -n 4 pruebas/test_hu_3_4.py pruebas/test_hu_4_1.py pruebas/test_hu_4_2.py pruebas/test_hu_5_1.py pruebas/test_hu_5_2.py pruebas/test_hu_6_3.py pruebas/test_hu_8_5_tras_firma.py -q` | 149 passed, 1 failed (`test_hu_5_1_modalidad_sin_ministraciones_no_pide_oficio_ni_lo_emite` por deriva de reloj WSL en `firma.py:235`, M-68) | Repetida aislada: 1 passed (19.37 s) | **150/150 en verde** |
| Recorrido E2E regresión vales | `pytest -p no:xdist pruebas/e2e/test_recorrido_hu_3_4.py -q` | 1 passed | — | **1/1 en verde** |
| Nuevos recorridos E2E PS (`W-69`) | `pytest -p no:xdist pruebas/e2e/test_recorrido_ps_w69.py -q` | 1.ª corrida: falló aserción de selector de M2 bloqueada (`#ministracion-2`) e import de fixture `SOLICITUDES_M3`. | 2.ª corrida: 2 passed (167.48 s) | **2/2 en verde** |

- **Total verificado sobre el estado final:** **166/166 pruebas en verde** (163 rápidas + 3 E2E en Chromium) y cero migraciones pendientes.
- **No ejecutado en esta entrega (por instrucción de pruebas mínimas y necesarias):** resto de la batería completa del sistema, `test_guia_ps.py` / `test_flujo_completo_ps.py` completos y `calculadora/pruebas` (sin cambios en `calculadora/`). Se recomienda correrlos en la integración final del plan `W-69` (`python herramientas/pruebas_afectadas.py --completa`).

### Qué cubre cada prueba nueva

- **`sistema/pruebas/test_ps_plan_w69.py` (13 pruebas rápidas):**
  1. `faltantes_ventanilla` de PS: 5 días hábiles y tope al `27/03/2026`.
  2. Dictamen técnico de PS: `30/04/2026` en plazo vs `01/05/2026` fuera de plazo.
  3. Vale por vencer (≤ 5 días naturales, «Por vencer · N días» y «Vence hoy») en servicios y en las 4 pantallas (`/contrato/vales/`, `/contrato/vales/<folio>/`, `/contrato/vivero/` y `?pestana=contrato`).
  4. Vale vencido al día 31 natural en PS: sin salida, sin backdating y sin reposición citando ROP 8.1.7 inciso e (línea 5931).
  5. Aviso de término de PS en plazo (`30/09/2026`) vs fuera de plazo (`01/10/2026`) por portal y ventanilla.
  6. Secuencias de fechas inválidas rechazadas en visita/cola/resultado/polígono, emisión de vale, salida de planta (incluyendo mensaje real de `SalidaForm`), pago anterior a aceptación, aviso de término anterior a firma y verificación anterior a firma.
  7. Plantaciones Navideñas (Concepto III): sin ministraciones, rechazo en `emitir_oficio` y `adjuntar_comprobante`, y dictamen técnico sin `None ha`.
  8. Devolución de M2 con ajuste proporcional (90 %): conserva importe ajustado al reenviar y `cierre.aprobado_ajustado` refleja el total verificado.
  9. Acuse `alta_portal` visible en pestaña Contrato (PDF HTTP 200) y estado «Revisado por la Delegación» en el portal tras `marcar_revisada`.
- **`sistema/pruebas/e2e/test_recorrido_ps_w69.py` (2 recorridos reales en Chromium):**
  1. Un mismo folio de PS Concepto I a través de las **8 etapas**: registro sin polígono inicial, carga posterior del terreno en Ubicación, visita en `/campo/`, devolución de `PS-REQ-10` con observaciones en `/validar/`, notificación de faltantes, rechazo U11 de misma copia y sustitución con documento nuevo, validación, dictámenes, Comité y acta, publicación, notificación, contrato, firma y comprobación del acuse `alta_portal` en Contrato (PDF HTTP 200), Vale de Planta, fechas inválidas rechazadas en `#form-salida`, dos salidas parciales de `Pino patula` verificando el saldo restante en tabla + `Oyamel` hasta `planta_entregada`, oficio y cuenta, M1 (70 %), primer acceso y aviso en portal, bloqueo de M2 sin verificación, marcado como revisado y confirmación visual en portal, verificación de superficie y sobrevivencia, M2 (30 %) y cierre en `ejercicio_cerrado`.
  2. Folio con vale por vencer visible en Delegación y Vivero, folio con vale vencido rechazado en vivero y con aviso `sin-reposicion` (línea 5931) en Delegación, y folio Concepto III (Plantaciones Navideñas) con planta surtida sin oficio ni comprobante en `Pagos` ni en `panel-oficios-por-emitir`.

---

## 4. Guía reproducible de pruebas manuales de Plantaciones Sustentables (PS)

### Preparación sin editar la base de datos

1. En `sistema/.env`, configurar `DEMO_ESCENARIO=por_programa` y `CARGAR_DEMO=1`.
2. Levantar entorno limpio desde `sistema/` (PowerShell + WSL):
   ```powershell
   wsl docker compose down -v
   wsl docker compose up --build -d
   wsl docker compose exec web python manage.py escenario_prueba cargar --programa PS
   wsl docker compose exec web python manage.py escenario_prueba estado --programa PS
   ```
   - Esto carga usuarios, catálogos, convocatorias, especies de vivero, modelos validados y mantiene los plazos de conclusión abiertos al `31/12/2026` (`G-28`).
   - Si se ejecuta después del `20/12/2026`, ampliar `cierre_recepcion` de PS desde `/administracion/convocatorias/` con la cuenta `admin` (sin editar BD).
   - Para inspeccionar estados históricos de vencimiento sin esperar días reales (firma a 1 día hábil, vale vigente con salida parcial y vale vencido sin reposición), levantar en un proyecto aparte con `DEMO_ESCENARIO=completo`.

### Roles y cuentas de demostración (`PS`)

*(Contraseña de demostración documentada en `documentacion/4_usuarios/GUIA_DE_INICIO.md`.)*

| Etapa | Rol | Usuario | Qué comprobar |
| --- | --- | --- | --- |
| **01 Registro y requisitos** | Delegación Amecameca | `del_amecameca` | Registrar solicitud PS Concepto I (4 ha, Tlalmanalco, archivos de `datos_prueba_programas/PS/`), omitir inicialmente el polígono opcional; tras devolución de Dirección, notificar en `?pestana=validacion`, verificar rechazo al re-subir la misma copia (U11), adjuntar copia nueva en `?pestana=requisitos` y reenviar. |
| **02 Visita y validación** | Delegación / Técnico / Dirección | `del_amecameca`, `tec_amecameca`, `dir_drff` | Adjuntar terreno declarado en `?pestana=ubicacion` (y repetir en otro folio con polígono desde registro), asignar/publicar visita (confirmar rechazo si fecha < recepción), levantar polígono y confirmaciones en `/campo/`, enviar a Dirección; primero devolver un requisito con observaciones en `/validar/`, luego validar al subsanarse. |
| **03 Dictámenes y Comité** | Dirección / Jurídica / Comité | `dir_drff`, `juridica`, `comite` | Emitir dictamen técnico (comprobar que Concepto III muestra `Desde 0.5 ha (sin tope)`) y jurídico; crear sesión de aprobación del Comité (marcar «Sesión inmediata demostrativa» en pruebas manuales), comprobar listado, quórum y registrar acta (`aprobada`). |
| **04 Resultados y contrato** | Dirección / Jurídica / Delegación | `dir_drff`, `juridica`, `del_amecameca` | Publicar resultados (`publicada`), registrar notificación de resultados en `/contrato/notificaciones/` (`notificada`), elaborar y enviar contrato (`contrato_en_delegacion`), registrar firma (`contratada`) y descargar/verificar el acuse **Acceso al portal** desde `?pestana=contrato` (`data-prueba="acuse-acceso-portal"`) y `?pestana=documentos`. |
| **05 Vale de planta** | Delegación / Vivero | `del_amecameca`, `vivero` | Emitir Vale de Planta (comprobar propuesta 1,100 pzas/ha, vigencia 30 días naturales y rechazo de fecha futura o anterior a firma); en `/contrato/vivero/` validar folio, intentar salida con fecha futura o anterior al vale (debe rechazarse), registrar 2 salidas parciales de la misma especie comprobando el saldo restante en pantalla hasta `planta_entregada`. Verificar también un vale por vencer (insignia amarilla `Por vencer`) y un vale vencido (rechazado en vivero y con aviso sin reposición ROP 8.1.7 inciso e). |
| **06 Primer pago** | Delegación / Dirección / Finanzas | `del_amecameca`, `dir_drff`, `finanzas` | Emitir oficio `OFP-PS-2026-XXXX` y subir comprobante de cuenta bancaria (`del_amecameca`); enviar M1 del 70 % (`dir_drff`); aceptar y pagar (`finanzas`). En un folio de **Concepto III (Plantaciones Navideñas)** comprobar que `?pestana=pagos` indica sin ministraciones y la bandeja no pide oficio. |
| **07 Portal y campo** | Persona beneficiaria / Delegación / Verificador | Cuenta activada en `/portal/primer-acceso/`, `del_amecameca`, `ver_amecameca` | Activar cuenta con CURP y código del acuse `alta_portal`, entrar con contraseña elegida y enviar **Aviso de término de actividades**; en Delegación marcar revisado y comprobar en el portal la insignia «Revisado por la Delegación»; registrar verificación en campo con superficie y sobrevivencia (y probar fecha < firma rechazada). |
| **08 Segundo pago y cierre** | Dirección / Finanzas | `dir_drff`, `finanzas` | Antes de la verificación (o con acta por aclarar), comprobar en `?pestana=pagos#ministracion-2` que M2 está bloqueada (`no se puede solicitar` / `Falta`). Tras aprobar la verificación, enviar, aceptar y pagar M2 (30 % o proporcional) y cerrar el expediente en `?pestana=seguimiento` (`ejercicio_cerrado`). |

### Restauración del entorno

```powershell
wsl docker compose down -v
wsl docker compose up --build -d
```

---

## 5. Pendientes técnicos vs. decisiones para PROBOSQUE y coordinación con otros agentes

### Pendientes técnicos (comunicados al Agente 1 y Agente 4)

1. **Para Agente 1 (Calendario y entorno · `M-73`):**
   - `sistema/datos/convocatorias_2026.json` mantiene recepción de PS hasta `20/12/2026` mientras `reglas/PS.json` fija cierre oficial `27/03/2026` y dictaminación `30/04/2026`. En pruebas manuales en diciembre sin reloj simulado, las etapas 01–03 muestran avisos de «fuera de plazo» (sin bloquear) y desde el `21/12/2026` la convocatoria cierra recepción.
   - `escenario_prueba` (`G-28`) amplía únicamente `fecha_limite_conclusion_actividades` al `31/12/2026` en `corto`/`por_programa`, no en `completo`.
   - En pruebas rápidas en paralelo sobre WSL puede ocurrir deriva de milisegundos del reloj (`firma.py:235`, `M-68`); repetir la prueba aislada confirma el resultado.
   - Integración pendiente: ejecutar la batería completa (`python herramientas/pruebas_afectadas.py --completa`) al unir las partes 1, 2, 3 y 4.
2. **Para Agente 4 (Portal y primer acceso · `M-74`):**
   - En el portal de PS, el plazo `recoger_planta` (y `fecha_limite_conclusion`/`entrega_comprobacion`) permanece listado en la tarjeta «Plazos» aunque el vale ya esté 100 % surtido o el aviso enviado (`portal/views.py:88-91`, `ejecucion/vistas/portal.py:162-166`).
   - En `nucleo/expediente_digital.py:211-227`, el acuse `alta_portal` cae en la carpeta `08_Seguimiento_y_Cierre` en lugar de `05_Formalizacion_y_Contrato`.
   - Se facilitó el enlace al acuse `alta_portal` directamente en la pestaña `Contrato` (`data-prueba="acuse-acceso-portal"`) y se corrigió la insignia de revisión del envío en `_portal.html` («Revisado por la Delegación»).
3. **Pendientes técnicos menores de PS fuera del alcance crítico de esta entrega:**
   - Validación asimétrica al subir terreno declarado en `Ubicación` (`subir_terreno_declarado` no valida municipio ni superficie mínima hasta `/campo/`).
   - Doble emisión de acuse `constancia_visita` y `constancia_visita_campo` al cerrar desde `/campo/`.
   - Quórum de PS (`dictamen/sesiones.py:106-109`): busca `"contralor"` pero `reglas/PS.json:62` nombra «Titular del Órgano Interno de Control de PROBOSQUE».
   - En Concepto III (`mantenimiento_navidenas`), `PS-REQ-14` está marcado opcional en `formatos_documentos.json:205` y `dictamen.json:243` solo lista `PS-REQ-09..12` para propiedad; además tras `planta_entregada` queda en «Por atender» de Dirección hasta el aviso de término.
   - Botón `#form-comprobante` sigue visible en `pagos/vistas/solicitudes.py:156` en estados finales cerrados/cancelados.

### Decisiones pendientes de confirmación con PROBOSQUE

- Confirmar si en **Plantaciones Navideñas (Concepto III)** el tope normativo de **1,250 piezas** (ROP PS 7.2) y la restricción de *Pinus patula* en ANP federal deben aplicarse como bloqueo estricto en el Vale de Planta o como advertencia operativa.
- Confirmar si la devolución de faltantes por la Dirección (`faltantes_direccion`, 5 días hábiles por supuesto `R-12`) debe bloquear el reenvío tras vencer o mantenerse como señalamiento operativo.
- Confirmar si en `PS` puede emitirse el Vale de Planta después de solicitar la 1.ª ministración cuando la Dirección solicita M1 antes de que la Delegación entregue el vale.
- Mantener abiertas las decisiones `A1`, `A2`, `R-22` y la confirmación de representación en portal (`D-158`).
