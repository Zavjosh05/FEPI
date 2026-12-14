# U47 · Cierre documental del plan del 11-dic

Rama `mejoras-interfaz-procesos`, corte de partida `2d67b2f` más las guías de llenado de `6d59a74` (14-dic-2026).
Reúne en un solo lugar las evidencias de cada tarea, las decisiones y preguntas abiertas y lo que las pruebas todavía
recorren con atajos. No certifica nada que no se haya comprobado. La validación integrada es [U48](frente_Q.md#u48).

## 1. Estado de las 51 tareas

| Estado | Tareas |
| --- | --- |
| Hechas con evidencia | U01 a U37, U40 a U46, U49 a U51 (47) |
| Hecha con este documento | U47 |
| Aplazadas con motivo, sin aprobar | U38 (espera A7) y U39 (espera A8) |
| Por hacer | U48, validación integrada sobre un mismo commit |

**Aplazamientos.** Un aplazamiento no equivale a una aprobación (frente K).

- **U38 · Borrador recuperable en el servidor.** A7 sigue sin respuesta: falta acordar titular, permisos, vigencia,
  anexos y eliminación antes de guardar datos personales a medias. Mientras tanto rige U18: la captura se guarda solo
  en el navegador, ligada a la cuenta, y se borra al salir. El registro por pasos (U33) no pierde datos ni archivos al
  cambiar de paso.
- **U39 · Comparar el uso antes y después.** A8 sigue sin respuesta: no hubo personal de PROBOSQUE disponible. Solo
  existe el ensayo interno de U01, sin participantes (anchos de pantalla, campos y pestañas, en
  [ANTECEDENTES.md](ANTECEDENTES.md)). Los tiempos y errores con usuarios quedan sin medir.

## 2. Evidencias por tarea

La bitácora y el avance traen el detalle de cada renglón. Los conteos son los que se anotaron al cerrar cada tarea.

| Tarea | Bitácora | Avance | Commit principal |
| --- | --- | --- | --- |
| U01 · Base y medición inicial | D-150, W-56 | MO-63, MO-64 | `05b4b25` |
| U02 · Guardar el contrato sin carrera | P-93 | MO-67 | `577d297` |
| U03 · Asignación por etapa y unidad | P-91 | MO-65 | `523ed2a` |
| U04 · Discrepancias del acta sin avalar el pago | P-92 | MO-66 | `7cc021f` |
| U05 · Calendario de entrega de PEG | P-95 | MO-69 | `1fba000` |
| U06 · Un solo acuse tras el aviso | P-94 | MO-68 | `dca30e0` |
| U07 · Visita sin terreno previo en PS y RHF | P-129 | MO-107 | `6463296` |
| U08 · Expediente de instituciones y dependencias | P-128 | MO-106 | `39d3d9b` |
| U09 · Documentos generados no bloquean | P-97 | MO-75 | `3b7e28f` |
| U10 · Primera visita de MFS sin motivo | P-98 | MO-76 | `8c70d1d` |
| U11 · Responder cada observación | P-130 | MO-108 | `b3171a1`, `bac606c` |
| U12 · Reportes de PEG desde el mes de firma | P-96 | MO-70, MO-72 | `66b8084`, `37d98d2` |
| U13 · Acuse por versión del reporte | P-99 | MO-77 | `221c85b` |
| U14 · Acciones y enlaces según el permiso | P-101, P-119 | MO-79, MO-97 | `7f1ef0e`, `3946046` |
| U15 · Siguiente paso de PEG | P-107, P-125 | MO-85, MO-103 | `49853dd`, `f97a2df` |
| U16 · MFS fuera del verificador de campo | P-108, P-125 | MO-86, MO-103 | `2aecfb1`, `f97a2df` |
| U17 · Caídas de la batería en paralelo | P-112 | MO-92 | `24a6bda` |
| U18 · Captura local por cuenta | P-109 | MO-87 | `ddfa62f` |
| U19 · Visitas abiertas, cerradas y estado real | P-106, P-132 | MO-84, MO-111 | `e14b99d`, `0df4895` |
| U20 · Tomar y volver a la misma lista | P-122, P-124 | MO-100, MO-102 | `e90316b` |
| U21 · Validación guiada | P-137 | MO-116 | `01d9947` |
| U22 · Portal: lo que le toca a la persona | P-116, P-118 | MO-93, MO-96 | `4e25c2a`, `9aa9b4d` |
| U23 · Un solo significado de cada plazo | P-120 | MO-98 | `6ac3760` |
| U24 · Todos los errores del registro en su campo | P-133 | MO-112 | `ec4196e` |
| U25 · Registro por perfil y campos opcionales | P-105, D-151, D-153 | MO-83, MO-94, MO-109 | `89016cb`, `2e41104`, `cd5e769` |
| U26 · Sesiones por tipo y actas pendientes | P-103, P-138 | MO-81, MO-117 | `1e8362e`, `30ad7a6` |
| U27 · Nombre de quien firma el contrato | P-104 | MO-82 | `6e4c879` |
| U28 · Menú por puesto | P-102, P-139 | MO-80, MO-118 | `adfb358`, `8b317f1` |
| U29 · Acciones y esperas por puesto | P-123, P-125, P-132, P-145 | MO-101, MO-103, MO-111, MO-124 | `9286a8f`, `1c88cc5` |
| U30 a U32 y U37 · Bandeja de tareas, resumen, comprobante y regreso | P-141 | MO-120 | `be1dfe5` |
| U31 tras la firma en los seis programas | P-145 | MO-124 | `1c88cc5` |
| U33 · Registro en cinco pasos | P-134, G-23 | MO-113 | `868d21d` |
| U34 · Aviso y acuse en lenguaje de oficina | P-142, P-146 | MO-121, MO-125 | `4ceb1a6`, `d01f23c` |
| U35 · Elegibilidad y prioridad | P-140 | MO-119 | `6adc089` |
| U36 · Saldos y ministraciones | P-126 | MO-104 | `4287e96` |
| U40 · UTF-8 en la Calculadora | P-100 | MO-78 | `490f28d` |
| U41 · CC por pantalla, persona moral e institucionales | P-151 | MO-132 | `513542e` |
| U42 · MFS de la ventanilla al cierre | P-150 | MO-131 | `513542e` |
| U43 · PS sin el polígono inicial | P-148 | MO-128 | `f2aca03` |
| U44 · RHF con y sin vale | P-144 | MO-123 | `9f1c51f` |
| U45 · PSAHEM hasta los dos cheques | P-149 | MO-129 | `64aed7d` |
| U46 · PEG anual sin piloto | P-152 | MO-133 | `3e29d17` |
| U49 · Envíos y altas dobles | P-110, P-113 | MO-89 | `ccfc7c8` |
| U50 · Recuperar el registro anterior | P-111, P-114 | MO-90 | `9099f1c`, `28be5bd` |
| U51 · Folio externo y su cotejo | P-115, P-121, P-131 | MO-90, MO-99, MO-110 | `1a7516f`, `0541132`, `0fb3886` |

Trabajo posterior al plan que se integró en la misma rama: cierre de la ventanilla con la convocatoria (P-147),
escenario corto y scripts por programa (G-24 a G-26), acuse separado del documento de solicitud (D-154), acuse del
Comité por expediente y nombres explícitos (D-155, P-154), revisión de pruebas (P-153), selector por impacto (W-65) y
variaciones en las guías de llenado (`6d59a74`, G-27).

## 3. Decisiones del plan

| Clave | Estado | Cómo opera hoy el sistema |
| --- | --- | --- |
| A1 | Pendiente de PROBOSQUE | Un incumplimiento deja acta y evidencia por aclarar, sin sanción automática ni aval del pago (U04). |
| A2 | Pendiente de PROBOSQUE | Quinto día hábil configurable (D-105); no se rectifican envíos previos (U05). |
| A3 a A6 | Aprobadas el 13-dic (D-152) | Aplicadas en U07, U08, U11, U30, U31, U33 y U37. |
| A7 | Pendiente | U38 aplazada (sección 1). |
| A8 | Pendiente | U39 aplazada (sección 1). |
| A9 a A11 | Aprobadas el 13-dic (D-152) | Aplicadas en U25.b, U49.b, A10 (P-127, P-135) y U51.b. |

## 4. Preguntas abiertas para PROBOSQUE

Cada una tiene un supuesto explícito en el sistema; ninguna detiene el cierre.

1. **A1 y A2** (sección 3).
2. **Supuestos aplicados con la aprobación del 13-dic (M-51):**
   - nombramiento con fundamento o poder para una dependencia;
   - que la aclaración la acepte la Dirección que observó;
   - visita sin terreno en PS y RHF;
   - reingreso en PEG con acuerdo del CASPEG;
   - cotejo del folio externo en la Dirección antes de validar;
   - datos del asesor en PSAHEM.
3. **PEG (M-32):**
   - si un reporte actualizado después del límite se marca «fuera de plazo» y su acuse conserva que la primera
     entrega fue en plazo;
   - si la leyenda «supuesto sin anexo en Gaceta» de la declaratoria debe verse en ventanilla.
4. **Acceso (P-119):** si quien intervino en un expediente puede consultarlo en solo lectura y si el 403 debe
   explicar quién lo atiende.
5. **Segunda convocatoria (R-22):** si se emite y qué cambia en ella.
6. **Dudas de las ROP desde los sprints:**
   - plazos sin días (R-05);
   - tabla de puntos de CC (R-06);
   - formatos FO-PB-509-A, 520-B, modelo de contrato y oficio de pago (R-07);
   - planta reintegrada en RHF (P-40);
   - datos reales anonimizados (G-06);
   - servidor de demostración (T-12).
7. **Parte D** de [PREGUNTAS_PENDIENTES_PROBOSQUE.md](../PREGUNTAS_PENDIENTES_PROBOSQUE.md).

Pendientes internos, por decidir con Joshua:

- formulario de campos extra de la convocatoria o corrección del manual (P-67);
- etiqueta «Por atender» de la bandeja (P-42);
- publicación del sitio en GitHub Pages (C-11);
- paso de la rama a `main` y alineación de `prototipos`, después de U48.

## 5. Lo que las pruebas todavía recorren con atajos

Revisión de los controles de la [sección 21 del plan](../REVISION_UI_Y_PROCESOS_11_DIC.md#cobertura) sobre el corte de
este documento.

| Control | Situación actual | Lo que queda sin recorrer por pantalla |
| --- | --- | --- |
| U04 · Acta | La lista del acta y la aclaración se prueban en servicios y en Chromium (P-92, `daac7ed`). | `_flujo_operacion.py` sigue llevando el expediente a `comprobacion_enviada` para abrir la vista móvil de verificación. Lo usan los recorridos de `_flujo_programa.py`, no las guías. |
| U05 · Calendario | HU-4.3 y HU-8.11 alineadas a D-105; el día 7 abierto y el 8 vencido, y un segundo corte configurable (P-95). U46 recorre el año entero con el reloj. | Nada adicional detectado. |
| U07 y U10 · Mapa | U43 programa la visita sin polígono y el técnico lo levanta en pantalla; U41, U42 y U44 dibujan o importan en el mapa. | `permitir_sin_terreno` y `vertices_json` escritos directamente siguen en pruebas de servicio de HU-1.3 y HU-8.6 y en `_flujo_operacion.py`. Son preparación de datos, no prueba del mapa. |
| U11 y U13 · Copias | Misma copia, sustitución y aclaración probadas (P-130); acuse por versión con fecha y huella (P-99). | Nada adicional detectado. |
| U14 y U15 · Acceso | Rastreador de enlaces por cuenta (`test_hu_8_4_enlaces.py`) y pruebas por puesto (P-119, P-139). | La consulta en solo lectura de quien intervino está por decidir (sección 4). |
| U49 a U51 · Registro | Reenvío, PEG por persona y ejercicio, recuperación visible, folio externo y cotejo (P-113 a P-115, P-131). `test_hu_1_1_duplicados.py` envía por el cliente de Django a propósito, para contar el segundo POST. | La concurrencia real de dos navegadores no se ejercita. Sin JavaScript solo se prueba el filtro de HU-8.1. |
| U41 a U46 · Relevos | Las seis guías registran por pantalla (`Tramite.registrar`, `capturar_por_pantalla`), dictaminan por pantalla (P-143) y cambian de cuenta por la bandeja. Los servicios que importan las guías solo leen para comprobar (`reportes.periodos`, `planta.saldo_planta`) o cargan el catálogo de viveros que en la demostración carga `contrato/demo.py`. | En `pruebas/e2e/` quedan 189 llamadas a `page.goto`; 5 apuntan a la bandeja. Hasta U48 no se mide cuántas tareas se localizan desde el inicio del puesto. |

Preparación de datos y rendimiento: los cambios de estado de `_flujo_operacion.py`, `test_recorrido_tropiezos_s2.py`,
`fixtures_m3.py` y `test_hu_5_1.py` se conservan como preparativos. Sus límites quedan descritos en la tabla.
Duración medida de las guías pesadas: U42 (MFS) en la tanda de `513542e`, U44 en 126,70 s, U45 en 96,12 s y U46 en
313,65 s.

## 6. Documentos sincronizados en U47

| Documento | Cambio |
| --- | --- |
| [Manual de usuario](../../4_usuarios/MANUAL_DE_USUARIO.md) | Acuse y documento de solicitud separados (D-154); acuse de resolución del Comité y nombres `NOMBREDOC-FOLIO` en Documentos, Expediente digital y ZIP (D-155, P-154); tarjeta «Lo que le toca» del portal (U22). El resto de las tareas ya estaba en el manual. |
| [Matriz de pasos y actores](../MATRIZ_PASOS_Y_ACTORES.md) | Pasos 2, 9 y 13: acuse separado, ventanilla según la convocatoria (P-147), acuse del Comité por expediente y revisión del entregable de MFS en la Dirección (U16, P-150). |
| [Guía del CRUD](../../../datos_prueba_programas/CRUD_PROGRAMAS/GUIA_CRUD_PROGRAMAS.md) y su PDF | El tramo 9 decía que CC volvía a la ventanilla al reactivarlo; con la convocatoria archivada ya no vuelve hasta publicarla de nuevo (P-147), como comprueba `test_flujo_crud_programas.py`. |
| Guías de llenado de los seis programas | Revisadas las variaciones de `6d59a74`: solo agregan archivos y entradas, no cambian el caso base; las CURP tienen dígito verificador correcto. Registradas como G-27. |
| Persistencia | Sin regenerar: desde `bac606c` (79 tablas) no hay migraciones nuevas; `convocatorias/models.py` solo ganó métodos. |
| Capturas | Las del manual no se rehicieron en U47; U48 debe rehacerlas en el corte que valide. |

Comprobaciones de la aceptación de U47:

- **`MODO=validar`** (`herramientas/revisar_formulario_registro.py`): las siete guías, incluida CC persona moral, se
  registran con su acuse de recepción, con sus campos y archivos, y todo se deshace al final.
- **`SIMULAR=1`** (`herramientas/inyectar_registros.py`, un registro por programa): seis solicitudes llegan a
  «Dictaminada» por la ventanilla y los servicios de visita, validación y dictámenes; nada queda en la base.
- **Persistencia:** sin cambio de modelo, así que no se regeneró.
- **Pendientes:** ninguno se certificó como aprobado.
