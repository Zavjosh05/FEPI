# Plan de trabajo · Convocatorias públicas, registro y operación de campo

**Sistema de programas de PROBOSQUE · rama `mejoras-operacion` (sale de `integracion-procesos-3fn`, commit `ac5682c`) ·
8 de diciembre de 2026 · bitácora `W-46` · versión 2: decisiones del equipo aplicadas (`D-69` a `D-77`)**

Este documento **solo planea**. No hay nada implementado todavía. Cada paso dice qué se pidió, qué tiene hoy el
sistema (revisado en el código y en las Reglas de Operación 2026), qué dicen las reglas, qué hay que hacer, en qué
archivos, con qué pruebas y cuándo se da por terminado. Lo que se pidió «checar» o «investigar» ya se investigó: el
resultado está en el apartado «Lo que ya se revisó» de cada paso, con su fuente.

Las 28 peticiones se numeran igual que en la solicitud original («Punto 1» a «Punto 28»). El orden de ejecución es
otro («Paso 01» a «Paso 31») y está pensado para que nada se construya dos veces: primero los cimientos (usuarios,
convocatorias, folio), luego el portal público, luego el registro, luego los roles nuevos y el flujo, y al final el
dictamen, el Comité, el seguimiento y la auditoría.

---

## 1. Reglas para quien ejecute este plan

1. Leer `AGENTS.md` completo antes de empezar. Todo lo que dice sigue valiendo, con una excepción autorizada para
   este trabajo: **se trabaja en la rama `mejoras-operacion`**, no en `main`. Al terminar se sube esa rama; `main` y
   `prototipos` no se tocan hasta que Joshua lo pida.
2. **Un paso = una tarea = un commit**, con sus pruebas en verde, su renglón en la bitácora y su estado en `AVANCE.md`.
   Mensaje en español, con el identificador de la historia cuando lo tenga (`HU-1.1: …`, `HU-8.3: …`). Sin líneas de
   coautoría ni firmas de herramientas.
3. Registrar el paso en el tablero (`AGENTS.md`, sección 9) **antes** de tocar archivos y declarar los archivos.
4. **Mandan las Reglas de Operación.** Requisitos, plazos, montos y superficies salen de `sistema/reglas/*.json` con su
   numeral. Lo que las reglas no digan se guarda como **supuesto configurable** (en `sistema/datos/*.json`, editable) y se
   anota como duda para el cliente en `PREGUNTAS_PENDIENTES_PROBOSQUE.md`.
5. `sistema/reglas/*.json` se extrae de las ROP y no se edita a mano para cambiar su sentido. Lo que sea
   interpretación del sistema (aplicabilidad de criterios, pesos, flags) va en `sistema/datos/` o en
   `datos/sistema.json → ajustes_reglas`.
6. Cada cambio de modelos: migración aditiva, `makemigrations --check`, y regenerar `sistema/docs/modelo_datos.md`, el
   diseño de persistencia y el modelo relacional (AGENTS.md, sección 4).
7. Cada historia nueva o cambiada: `sistema/especificacion/modelo.json`, propuesta
   (`herramientas/propuesta/actualizar_propuesta.py`) y nota en `documentacion/1_proyecto/historias/CAMBIOS_HU.md`, con
   el formato «Como [rol], quiero [acción], para [beneficio]» y criterios de aceptación con su prueba `test_hu_x_y_…`.
8. Datos de prueba ficticios. Nada de datos personales reales en código, URL, registros ni commits. Los listados
   públicos de PROBOSQUE (nombres de personas beneficiarias) **no se copian al repositorio**: solo se enlazan y se
   guardan cifras agregadas (Paso 06).
9. Sin dependencias externas en tiempo de ejecución: bibliotecas de interfaz copiadas en `sistema/estaticos/vendor/`.
   Los enlaces a documentos oficiales de PROBOSQUE son enlaces, no dependencias.
10. Fechas en UTC en la base y en hora del centro de México en pantalla (`timezone.localtime()`).

### Identificadores propuestos

Las peticiones nuevas se agrupan en un módulo nuevo, **M8 · Convocatorias, administración y operación de campo**
(M7 es la Calculadora). Joshua confirma la numeración antes del Paso 01.

| Historia propuesta | Puntos | Rol principal |
| --- | --- | --- |
| HU-8.1 Convocatorias vigentes antes de iniciar sesión | 1 | Persona interesada |
| HU-8.2 Histórico de programas y estadísticas del ejercicio | 1 | Persona interesada |
| HU-8.3 Catálogo de programas y convocatorias | 19 | Administración |
| HU-8.4 Usuarios, departamentos y permisos | 19 | Administración |
| HU-8.5 Asignación de expedientes y filtros de la bandeja | 18 | Titular de unidad |
| HU-8.6 Visita técnica de campo (técnico) | 13, 16 | Técnico de la Delegación |
| HU-8.7 Verificación de cumplimiento en campo (verificador) | 13 | Personal verificador |
| HU-8.8 Expediente digital y documentos con formato | 17 | Todas las unidades |
| HU-8.9 Autorización para corregir un paso anterior | 24 | Titular de unidad |
| HU-8.10 Programación de expedientes en las sesiones del Comité | 27 | Secretaría Técnica del Comité |
| HU-8.11 Reportes periódicos de la persona beneficiaria | 28 | Persona beneficiaria; Delegación |

Los demás puntos cambian historias existentes: HU-1.1 (puntos 3, 4, 5, 7, 8, 9, 10, 11, 14), HU-1.2/1.4 (23),
HU-1.3 (13, 14, 16), HU-2.1 (21, 22, 25, 26), HU-2.3 (27), HU-4.1/4.3 (28), HU-4.2 (13) y la forma de notificar (20).

---

## 2. Orden de ejecución

| Paso | Punto | Qué | Depende de | Tamaño |
| --- | --- | --- | --- | --- |
| 00 | — | Preparación: tablero, insumos y decisiones (sección 3) | — | S |
| **Fase 1** | | **Cimientos** | | |
| 01 | 19 | Usuarios, departamentos, roles y permisos (CRUD) | 00 | L |
| 02 | 19 | Programas y convocatorias (CRUD escalable) | 01 | L |
| 03 | 12 | Un solo folio: el de solicitud | 00 | M |
| 04 | 6 | Delegación que corresponde al municipio (cerrar lo que falta) | 00 | S |
| **Fase 2** | | **Portal público** | | |
| 05 | 1 | Convocatorias vigentes, reglas y formatos antes de iniciar sesión | 02 | M |
| 06 | 1 | Histórico de programas, resultados y estadísticas (con dummy 2026) | 02, 05 | L |
| 07 | 2 | Datos y validaciones para seguimiento de años anteriores | 02, 03 | L |
| **Fase 3** | | **Registro de la solicitud (HU-1.1)** | | |
| 08 | 5 | Número interior opcional | — | S |
| 09 | 3 | Varios grupos prioritarios a la vez | — | S |
| 10 | 11 | Sugerencias a partir de la CURP | — | M |
| 11 | 7 | Superficie mínima por programa y concepto | — | S |
| 12 | 4 | Solo los documentos que hay que subir, con la estructura de los formatos A y B | 08–11 | L |
| 13 | 14 | El polígono se sube en la sección de documentos | 12 | M |
| 14 | 10 | Visor de archivos | 12 | M |
| 15 | 9 | Avisos flotantes que llevan al primer campo con error | 12 | M |
| 16 | 8 | Revisión de todas las validaciones: nada truena | 08–15 | L |
| **Fase 4** | | **Flujo y roles operativos** | | |
| 17 | 16 | Flujo: registro → acuse → visita → constancia de visita | 12, 13 | L |
| 18 | 18 | Asignación de expedientes y filtros | 01, 17 | M |
| 19 | 13 | Interfaz del técnico de campo (mapa, puntos, coordenadas, fotos) | 17, 18 | L |
| 20 | 13 | Interfaz del verificador de cumplimiento | 18, 19 | M |
| 21 | 17 | Expediente digital, documentos generados y formatos con encabezado | 19, 20 | L |
| 22 | 23 | Comentar solo lo que no se aprueba | — | S |
| 23 | 24 | No modificar un paso anterior sin autorización del superior | 01 | M |
| **Fase 5** | | **Dictamen y Comité** | | |
| 24 | 21 | Dictamen técnico dinámico según el perfil del expediente | 17 | L |
| 25 | 22, 26 | Criterios de priorización: informativos, con puntaje o fuera | 24 | M |
| 26 | 25 | Por qué es o no factible en el dictamen | 24, 25 | S |
| 27 | 27 | Cola ponderada que asigna cada expediente a una sesión del Comité, con tiempo límite | 01, 25 | L |
| **Fase 6** | | **Seguimiento y notificaciones** | | |
| 28 | 28 | Reportes periódicos de la persona beneficiaria y su monitoreo | 03, 21 | L |
| 29 | 20 | Notificar solo cuando algo está mal | 17–28 | M |
| 30 | 15 | Quitar los pasos que quedaron redundantes | 17–29 | M |
| **Fase 7** | | **Cierre** | | |
| 31 | — | Auditoría, batería completa, flujo de prueba por programa, documentación, commit y subida | todo | L |

Tamaño: S, hasta medio día; M, uno a dos días; L, tres o más días (orientativo).

**Pasos que pueden ir en paralelo** (no tocan los mismos archivos): 03 y 04 con 01; 08, 09, 10 y 11 entre sí; 22 con
cualquier paso de la fase 4; 06 con la fase 3. Los pasos que tocan `registrar.html`, `formularios_dinamicos.py` o
`recepcion/servicios.py` van en fila.

---

## 3. Paso 00 · Preparación, insumos y decisiones

### 3.1 Qué hacer

1. Registrar el paso en el tablero de `AGENTS.md` con la rama `mejoras-operacion`.
2. Las decisiones de la sección 3.3 ya están tomadas y anotadas en la bitácora (`D-69` a `D-77`). Agregar a
   `PREGUNTAS_PENDIENTES_PROBOSQUE.md` una parte D con las preguntas al cliente que quedan (sección 3.2 y DEC-1).
3. **Los insumos de la sección 3.2 no están disponibles** (confirmado por el equipo el 8-dic-2026). Ningún paso espera
   por ellos: se construye con el formato estándar o el supuesto que indica la tabla, configurable, y se marca como
   supuesto en la bitácora. Si PROBOSQUE los entrega después, se reemplazan sin cambiar el flujo.

### 3.2 Insumos que no están disponibles y cómo se cubren

Revisado el repositorio y el sitio público de PROBOSQUE (sección 11). Las ROP 2026 (`sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt`)
traen el texto de FO-PB-501-A, FO-PB-501-B y FO-PB-502, pero **no** los siguientes. El equipo confirmó que no los tiene,
así que cada uno se cubre como dice la última columna (supuesto configurable y pregunta al cliente):

| # | Insumo | Para qué paso | Dónde se buscó | Cómo se cubre |
| --- | --- | --- | --- | --- |
| I-1 | **FO-PB-520-B** «Propuesta de actividades que permitan mantener o incrementar los almacenes de carbono» (CC) | 20, 21 | ROP (solo se menciona, línea 4094); sitio de PROBOSQUE (no está publicado) | Formato estándar con la clave FO-PB-520-B y la leyenda «versión del sistema»: actividades comprometidas, superficie, calendario y firmas, con los campos que piden las ROP de CC |
| I-2 | **FO-PB-509-A** «Informe Final de Actividades» | 21, 28 | Igual que I-1 | Formato estándar con la clave FO-PB-509-A y la misma leyenda: actividades realizadas contra lo comprometido, evidencias, firmas de la persona beneficiaria y del personal comisionado (ROP CC, línea 4094) |
| I-3 | Formato del reporte mensual del Guardabosque (PEG, ROP 8.1.7 l) y su calendario | 28 | ROP PEG; sitio (no está) | Formulario estándar con las actividades de 8.1.7 g, h, j y m; calendario supuesto: un reporte por mes calendario desde el mes de la firma, con fecha límite configurable (por omisión, el quinto día hábil del mes siguiente) |
| I-4 | Formatos internos de visita técnica, Diagnóstico Técnico, verificación en campo y entrega de planta | 19, 20, 21 | No aparecen en las ROP ni en el sitio | Formatos estándar del Paso 21 (constancia de visita, acta de verificación, minuta) |
| I-5 | Organigrama: quién es el superior que autoriza correcciones | 23 | No está en el repositorio | DEC-7: el titular de la unidad que hizo el paso |
| I-6 | Integrantes del Comité de cada programa | 27 | ROP: solo cargos | Ya no hace falta: con DEC-6 el Paso 27 programa sesiones, no reparte entre integrantes |
| I-7 | Cifras consolidadas por año | 06 | El sitio solo publica listados en PDF | Se calculan de los listados públicos; donde no se pueda, «sin dato publicado» |

No hacen falta como insumo (son públicos y se enlazan): las ROP 2026 por programa, la Convocatoria 2026, la
convocatoria y ROP del PEG, FO-PB-501-A, FO-PB-501-B, FO-PB-502 y la Solicitud Única del PEG en DOCX, y los listados
de resultados de 2016 a 2026 (sección 11).

### 3.3 Decisiones tomadas

Cada una chocaba con algo de las ROP o dejaba dos caminos. El equipo respondió el 8-dic-2026; la última columna dice
lo que quedó y su renglón en la bitácora. Las que se apartan de las ROP se anotan también como pregunta al cliente.

| # | Tema | Conflicto | Decisión |
| --- | --- | --- | --- |
| DEC-1 | Folio único (Punto 12) | Las ROP dicen que quien ya solicitó otro programa «conservará el folio ya asignado al expediente existente» (PSAHEM, línea 1729; RHF, 3019; CC, 4408; PS, 5640) y FO-PB-501-A pide «Folios de Refrendo / Mantenimiento (2023, 2024, 2025)» | Un solo folio visible: el de solicitud. La relación entre solicitudes del mismo predio se guarda internamente (sin mostrar `PRED-…`) y los folios de solicitudes anteriores se muestran como «Folios anteriores» donde el formato los pide. Preguntar a PROBOSQUE si «conservar el folio» significa reutilizar el número. **Aceptada (`D-69`)** |
| DEC-2 | Número interior opcional (Punto 5) | FO-PB-502 dice «Es obligatorio el llenado de todos los campos» | Campo opcional; si va vacío, el FO-PB-502 generado imprime «S/N». Así el formato queda lleno. **Aceptada (`D-70`)** |
| DEC-3 | Notificar solo si algo está mal (Punto 20) | Las ROP obligan a notificar resultados, cita a firma y pagos (p. ej., «La notificación de los pagos se realizará a través de las Delegaciones», línea 2293) | Se quitan los avisos de «todo bien» que no exige ninguna regla; se conservan los que las ROP exigen aunque sean positivos. **Aceptada (`D-71`)** |
| DEC-4 | Polígono en documentos (Punto 14) | En CC, PS y RHF el polígono lo levanta la Delegación en la visita (ROP; `formularios_programas.json → nota_rfn`); en MFS lo entrega el prestador (FO-PB-501-B, punto 8, shapefile) | En documentos se sube el archivo que la persona trae (polígono si lo tiene, o plano/croquis); el polígono oficial lo fija la constancia de visita del técnico (Paso 19). Para MFS-ETF el shapefile es obligatorio en documentos. **Aceptada (`D-72`)** |
| DEC-5 | Criterios informativos (Puntos 22 y 26) | El punto 22 dice que los informativos no piden nada; el 26, que llevan «cumple / no cumple / no aplica» | Tres tipos: (a) con puntaje (PSAHEM, PEG, MFS): número con marcador del valor esperado; (b) preferencia que sí ordena al Comité (CC, PS, RHF): cumple / no cumple / no aplica; (c) informativo que no se usa para nada: se quita de la captura y queda solo como texto de consulta. **Aceptada (`D-73`)** |
| DEC-6 | Comité (Punto 27) | Las ROP hacen al Comité un órgano colegiado que resuelve en sesión; no prevén colas ni reparto | **Aceptada con aclaración del equipo (`D-74`)**: el mecanismo decide **a qué sesión va cada expediente**, según su importancia (puntaje y preferencias de las ROP), su antigüedad, la importancia del programa y su tamaño, con tiempo límite; no reparte expedientes entre integrantes. El diseño queda a criterio de quien planea (Paso 27). La resolución sigue siendo el acta de la sesión |
| DEC-7 | Autorización del superior (Punto 24) | Las ROP no lo prevén | Supuesto interno: el titular de la unidad que hizo el paso autoriza; queda en la trazabilidad. **Aceptada (`D-75`)** |
| DEC-8 | Convocatorias «activas» hoy | Al 8-dic-2026 la recepción de 2026 ya cerró | **Cambiada por el equipo (`D-76`)**: en los datos de demostración, la recepción de las convocatorias 2026 se extiende **hasta el 20 de diciembre de 2026**, con la marca «fecha de demostración» (no es la fecha de las ROP). Baja prioridad: no se invierte más esfuerzo que cargar esas fechas. La página sigue mostrando el estado según las fechas |
| DEC-9 | Dummy 2026 (Punto 1) | PROBOSQUE ya publicó listados 2026 | El dummy solo cubre las **estadísticas de cierre** de 2026 (se borra solo al cerrar el ejercicio); los listados reales 2026 se enlazan. **Aceptada (`D-77`)** |

---

## 4. Fase 1 · Cimientos

### Paso 01 · Punto 19 (segunda parte) · Usuarios, departamentos, roles y permisos (HU-8.4)

**Qué se pidió.** CRUD de usuarios con sus permisos o departamento. Solo el administrador.

**Lo que ya se revisó.** Cada usuario pertenece a una `Unidad` (`nucleo/models.py`, línea 33) y su grupo de Django es el
del tipo de unidad (`sincronizar_grupo`, línea 107). Los tipos son fijos (`TipoUnidad`: delegación, dirección,
jurídica, secretaría del Comité, administración y finanzas, vivero, fiduciaria, otra). No hay roles dentro de una
unidad (todas las personas de una Delegación hacen lo mismo) ni pantalla propia: hoy se usa el admin de Django. Los
técnicos (`Tecnico`, línea 127; `datos/tecnicos.json`) son un catálogo **sin cuenta**.

**Qué hacer.**

1. Modelo de **rol dentro de la unidad** (`RolUsuario` o grupos adicionales de Django): `operador` (lo de hoy),
   `titular` (autoriza correcciones, Paso 23; reparte trabajo, Paso 18), `tecnico_campo` (Paso 19),
   `verificador` (Paso 20), `administrador`. Un usuario puede tener varios.
2. Ligar `Tecnico` con `Usuario` (FK opcional `usuario`) para que el técnico entre al sistema y vea solo lo suyo.
3. Pantalla `/administracion/usuarios/` (no el admin de Django): lista con filtros (unidad, rol, activo), alta,
   edición, **desactivar** (nunca borrar: la trazabilidad protege los registros con `PROTECT`), cambio de unidad con
   motivo, restablecer contraseña con contraseña temporal de un solo uso y cambio obligatorio al entrar.
4. Pantalla de **departamentos** (`Unidad`): alta, edición, municipios de cada Delegación (lee lo del Paso 04).
5. Permisos: una tabla `datos/permisos.json` (rol → acciones) y una función única `nucleo.permisos.puede(usuario,
   accion, expediente=None)` que usen las vistas nuevas; las existentes siguen con `exigir_unidad` y se migran poco a
   poco.
6. Solo `administrador` entra a `/administracion/`. Todo cambio de usuario queda en la trazabilidad (quién, cuándo,
   antes y después).
7. Usuarios de demostración nuevos: `tec_amecameca` (técnico), `ver_amecameca` (verificador), `tit_amecameca`
   (titular), y actualizar la tabla de `sistema/README.md`.

**Archivos.** `nucleo/models.py`, migración de `nucleo`, `nucleo/permisos.py` (nuevo), `nucleo/views_admin.py` o app
nueva `administracion/`, plantillas, `datos/permisos.json`, `nucleo/demo.py`, `sistema/README.md`,
`documentacion/4_usuarios/` (manual y guía).

**Pruebas.** `test_hu_8_4.py`: alta, edición, desactivación, no se puede borrar un usuario con historial, una persona
sin rol `administrador` recibe 403, trazabilidad con valores anteriores y nuevos, el técnico solo ve sus visitas.

**Terminado cuando** el administrador puede dar de alta un técnico y un verificador desde la interfaz y esas
cuentas entran con su vista propia.

### Paso 02 · Punto 19 (primera parte) · Programas y convocatorias (HU-8.3)

**Qué se pidió.** CRUD de los programas de PROBOSQUE (antiguos y nuevos) y de sus convocatorias, fácil de agregar,
modificar y eliminar, escalable y no limitado a los datos que hoy se piden. Solo el administrador.

**Lo que ya se revisó.** `Programa` y `Ejercicio` (`nucleo/models.py`, línea 218) existen; un ejercicio carga sus reglas
desde `reglas/<CLAVE>.json` (`datos`) y tiene `fecha_inicio`, `fecha_fin` y `vigencia_supuesta`. No hay entidad
«convocatoria» ni documentos públicos asociados. Los programas históricos tenían otros nombres (PROCARBONO,
PRORRIM, Reforestando EDOMÉX, Restauración Ecológica de Ecosistemas Forestales, Plantaciones Forestales Comerciales –
Reconversión Productiva; sección 11).

**Qué hacer.**

1. Modelos nuevos (app `convocatorias/`):
   - `ProgramaHistorico` o campo `nombres_anteriores` en `Programa` (nombre, años) para ligar PROCARBONO → CC, etc.
   - `Convocatoria`: programa, ejercicio, título, estado (`borrador`, `publicada`, `cerrada`, `resultados`,
     `archivada`), fechas (publicación, apertura y cierre de recepción, publicación de resultados), resumen en
     lenguaje claro, «quién puede solicitar», «quién no puede» (inelegibles), qué se apoya y montos, superficie mínima
     y máxima, dónde se entrega (Delegaciones), contacto.
   - `DocumentoConvocatoria`: tipo (ROP, convocatoria, formato, guía, listado de resultados, fe de erratas, mapa,
     otro), título visible, URL oficial **o** archivo, fecha, orden.
   - `BloqueConvocatoria`: secciones libres (título, contenido en Markdown seguro, orden). Es lo que la hace escalable:
     un programa nuevo con información que hoy no se pide se cubre con bloques sin migraciones.
   - `CampoExtra` opcional (clave, etiqueta, tipo, valor) para datos estructurados nuevos.
2. Botón «Prellenar desde las reglas»: toma `reglas/<CLAVE>.json` (población objetivo, `inelegibles`, montos,
   `superficie`, `calendario_convocatoria`) y llena el borrador, con el numeral de cada dato.
3. Pantalla `/administracion/programas/` y `/administracion/convocatorias/`: lista, alta, edición, vista previa
   pública, publicar, cerrar, duplicar al año siguiente (usa `Ejercicio.generado_de`).
4. **Eliminar**: una convocatoria sin solicitudes se borra; con solicitudes solo se archiva. Un programa con
   ejercicios solo se desactiva. Confirmación explícita y trazabilidad.
5. Un programa nuevo sin `reglas/<CLAVE>.json` puede publicar su convocatoria informativa, pero **no** abrir la
   recepción en el sistema hasta tener reglas cargadas (validación con mensaje claro).
6. Cargar en la demostración las convocatorias 2026 de los seis programas con los enlaces de la sección 11.

**Archivos.** App nueva `convocatorias/` (modelos, admin, vistas, plantillas, `demo.py`), `probosque/settings.py`,
`probosque/urls.py`, `nucleo/management/commands/cargar_demo.py`, `datos/convocatorias_2026.json` (nuevo, enlaces).

**Pruebas.** `test_hu_8_3.py`: alta y edición con bloques, prellenado desde reglas con numeral, no se borra una
convocatoria con solicitudes (solo se archiva), un programa sin reglas no abre recepción, solo el administrador
entra, trazabilidad.

### Paso 03 · Punto 12 · Un solo folio: el de solicitud

**Lo que ya se revisó.** Hoy se ven dos folios: el del **predio** `PRED-000001` (`Predio.folio`, `nucleo/models.py`,
línea 540, «se conserva entre programas») y el de la **solicitud** `CC-2026-AME-0001` (`Expediente.folio`, línea 565).
El del predio aparece en el encabezado del expediente, el portal, acuses, dictámenes, contratos y oficios (11
plantillas: `grep -rn "predio.folio" --include=*.html`). Hay además folios de acuse (`AC-2026-…`) que son de cada
documento, no del trámite.

**Fundamento.** FO-PB-501-A y 501-B piden «Folio del Programa (2026)» y, en el comprobante, «Folio de solicitud»;
FO-PB-501-A pide también «Folios de Refrendo / Mantenimiento (2023, 2024, 2025)». Ver DEC-1.

**Qué hacer.**

1. Quitar `predio.folio` de **todas** las pantallas, PDF y del portal; en su lugar, nombre y municipio del predio.
2. El folio de solicitud es el único que se pide para consultar (portal, búsqueda de la bandeja, acuses).
3. Mantener `Predio` como entidad interna (liga solicitudes del mismo predio y alimenta el Paso 07); el campo
   `Predio.folio` se conserva en la base para no romper datos, pero no se muestra ni se busca por él.
4. En FO-PB-501-A y FO-PB-502 generados, «Folios anteriores» se llena con los folios de solicitud de años anteriores
   del mismo predio y programa (Paso 07).
5. Los folios de acuse siguen existiendo (identifican el documento), pero en pantalla se rotulan «Folio del acuse» y
   siempre van junto al folio de solicitud.

**Pruebas.** `test_hu_1_1_un_solo_folio_visible` (ninguna página ni PDF muestra `PRED-`), búsqueda por folio de
solicitud en bandeja y portal.

### Paso 04 · Punto 6 · Delegación que atiende cada municipio

**Lo que ya se revisó.** Ya está casi todo. Las ROP traen la tabla oficial (Convocatoria, base cuarta, líneas 646-758
de `ROP_PROBOSQUE_2026_texto.txt`, repetida en las ROP de cada programa): **9 Delegaciones Regionales Forestales y los
125 municipios** (Toluca 24, Naucalpan 23, Texcoco 20, Tejupilco 7, Atlacomulco 10, Coatepec Harinas 11, Valle de
Bravo 9, Amecameca 14, Jilotepec 7). El catálogo `reglas/catalogos.json → delegaciones` tiene exactamente esos 125 y
el GeoJSON de municipios también. El registro **ya se bloquea** si la Delegación del usuario no es la del municipio
(`recepcion/servicios.py`, líneas 264-269) y hay un fragmento que dice qué Delegación atiende
(`delegacion_de_municipio`, `recepcion/views.py`, línea 300). Las ROP dicen: «en ningún caso se podrán recibir
solicitudes en oficinas centrales del Organismo o en una Delegación Regional Forestal que no le corresponda» y no hay
otras oficinas receptoras.

**Qué falta.**

1. Que la leyenda aparezca **al elegir el municipio**, antes de capturar nada más, con nombre, dirección y teléfono
   de la Delegación que corresponde (los datos están en las ROP: agregarlos a `catalogos.json` con su línea), y que el
   resto del formulario quede deshabilitado si no corresponde.
2. Validar también la **ubicación del polígono**: si el polígono cae fuera del municipio declarado o en municipios de
   otra Delegación, avisar y no permitir el envío (hoy solo se informa en el dictamen, `geometria.ubicacion_en_municipio`).
3. Mostrar la misma tabla en la página pública del Paso 05 («¿Dónde entrego mi solicitud?») con buscador por municipio.
4. Cambiar `confirmada_con_cliente` a `true` cuando PROBOSQUE confirme (la tabla es de las ROP, así que la pregunta es
   solo de confirmación).

**Pruebas.** `test_hu_1_1_municipio_de_otra_delegacion_no_se_registra` (ya existe una parecida: ampliarla),
`test_hu_1_1_poligono_fuera_de_la_delegacion`, los 125 municipios tienen Delegación.

---

## 5. Fase 2 · Portal público

### Paso 05 · Punto 1 · Convocatorias vigentes antes de iniciar sesión (HU-8.1)

**Lo que ya se revisó.** La pantalla de entrada (`nucleo/templates/nucleo/entrar.html`) solo enlaza el portal de
seguimiento, los resultados (`/contrato/resultados/`) y el padrón (`/padron/`). El sitio de PROBOSQUE organiza las
convocatorias por año en una sola página larga, con documentos PDF/DOCX de nombres técnicos que no coinciden con su
título, nombres de programa que cambian de un año a otro y sin fechas de apertura y cierre visibles (sección 11).

**Qué hacer.**

1. Página pública `/` (o `/convocatorias/`) antes de iniciar sesión, con **las convocatorias resaltadas arriba**
   (tarjetas grandes por programa con su estado: «Recepción abierta hasta el …», «Cerrada», «Resultados
   publicados») y el botón «Iniciar sesión» en la cabecera. El histórico es un enlace visible pero secundario.
2. Ficha de cada convocatoria (lee el Paso 02), en este orden y en lenguaje claro:
   - **¿Qué apoya y cuánto?** (conceptos y montos de las ROP con su numeral).
   - **¿Quién puede solicitar?** (población objetivo y tipos de persona).
   - **¿Quién no puede?** (inelegibles de `reglas/<CLAVE>.json → inelegibles`, y el Listado de Personas Beneficiarias
     Incumplidas enlazado).
   - **¿Qué tengo que entregar?** Lista de documentos con la misma estructura de la sección IV del formato que aplica
     (FO-PB-501-A, 501-B o la solicitud del PEG), con un selector «soy persona física / núcleo agrario / persona
     jurídico colectiva / tengo representante legal» que filtra la lista (reusa la lógica del Paso 12).
   - **¿Qué debo respetar?** Superficie mínima y máxima, obligaciones principales, plazos, causas de cancelación,
     «El trámite es gratuito» y la leyenda de programa público.
   - **¿Dónde y cuándo?** Fechas y la Delegación por municipio (Paso 04).
   - **Documentos**: ROP, convocatoria, formatos editables y guías como **enlaces** a los archivos oficiales, cada uno
     con su nombre legible, tipo y tamaño.
3. Preguntas frecuentes por programa (bloques del Paso 02).
4. Accesible: contraste AA, tamaño de letra legible, navegación con teclado, funciona en teléfono, sin depender de
   JavaScript para leer.
5. Revisar con un script (`herramientas/verificar_enlaces_convocatorias.py`) que cada enlace oficial responde 200; si
   uno cambia, la página lo marca «no disponible» en lugar de romperse.
6. **Fechas de demostración (DEC-8, `D-76`, baja prioridad):** `datos/convocatorias_2026.json` carga las seis
   convocatorias 2026 con la recepción abierta **hasta el 20-dic-2026** y la marca «fecha de demostración». La
   ventanilla lee la misma fecha (una sola fuente: `Convocatoria.cierre_recepcion`), para que la página y el registro
   digan lo mismo. Si mover el periodo de la ventanilla rompe pruebas que dependen del calendario de 2026, la fecha de
   demostración se aplica solo a la página pública y se anota en la bitácora. No se cambia `reglas/*.json`.

**Pruebas.** `test_hu_8_1.py`: se ve sin sesión, las convocatorias vigentes aparecen antes que el histórico, el
estado cambia con el reloj simulado, el selector de tipo de persona filtra documentos, todo enlace tiene texto
legible. Recorrido de navegador `e2e/test_recorrido_hu_8_1.py` en escritorio y móvil.

### Paso 06 · Punto 1 · Histórico, resultados y estadísticas (HU-8.2)

**Lo que ya se revisó.** PROBOSQUE publica convocatorias, ROP y **listados** (beneficiarias, no factibles, lista de
espera, sin recurso, incumplidas) de 2016 a 2026, pero **ninguna cifra consolidada** (número de personas,
hectáreas, montos) en las páginas revisadas (sección 11). El sistema ya genera un padrón público al cierre
(`/padron/`, HU-6.3) y el informe anual del cierre del ejercicio.

**Qué hacer.**

1. Modelo `ResultadoEjercicio` (programa, año, fuente, `es_demostracion`, personas solicitantes, personas
   beneficiarias, hombres, mujeres, núcleos agrarios, grupos prioritarios, superficie apoyada (ha), monto ejercido,
   municipios atendidos, solicitudes no factibles, lista de espera, incumplidas, notas) y documentos ligados
   (`DocumentoConvocatoria` de tipo listado).
2. **Carga del histórico 2016-2025**: script `herramientas/extraer_historico_probosque.py` que descarga los listados
   oficiales de la sección 11 **a una carpeta temporal fuera del repositorio**, cuenta renglones, suma hectáreas y montos
   cuando el PDF los trae, y escribe solo las **cifras agregadas** con su fuente en `sistema/datos/historico_programas.json`.
   Donde no se pueda extraer, se anota «sin dato publicado». No se versionan nombres de personas. Si algún día llegan
   cifras oficiales (I-7), ganan y se anota la fuente.
3. Página `/historico/`: por año y programa (con el nombre que tenía entonces y a qué programa actual corresponde),
   cifras, gráficas sencillas (barras por año; usar la guía de visualización del proyecto) y enlaces a convocatoria,
   ROP, formatos y listados de ese año.
4. **Estadísticas automáticas desde 2026**: al ejecutar el cierre del ejercicio (HU-6.3) se calcula
   `ResultadoEjercicio` con los datos del sistema (solicitudes, aprobadas, beneficiarias, superficie y montos
   pagados, cumplimiento, reintegros, participación por sexo y grupo prioritario, municipios). El año cerrado queda
   con **los mismos archivos que 2026** (convocatoria, ROP, formatos, listados) más sus estadísticas.
5. **Dummy 2026**: `cargar_demo` crea `ResultadoEjercicio(2026, es_demostracion=True)` con cifras ficticias y una
   marca visible «Datos de muestra: se reemplazan al cerrar el ejercicio 2026». El cierre de 2026 **borra el dummy** y
   escribe los datos reales en la misma transacción. Una validación impide crear dummies para otro año.

**Pruebas.** `test_hu_8_2.py`: el dummy solo existe para 2026 y se muestra marcado, el cierre lo reemplaza, un año
histórico muestra sus documentos y cifras con fuente, el histórico no aparece antes que las convocatorias.

### Paso 07 · Punto 2 · Seguimiento de años anteriores

**Qué se pidió.** Preparar los datos para los casos en que se da seguimiento a un año anterior, validando contra las
reglas si se puede o no.

**Lo que ya se revisó (ROP 2026, `reglas/<CLAVE>.json → refrendo`).**

| Programa | ¿Se puede? | Qué dicen las reglas |
| --- | --- | --- |
| CC | Sí, refrendo | Beneficiaria del ejercicio **inmediato anterior**, que concluyó las actividades comprometidas; documentación legal que obre en PROBOSQUE con antigüedad de hasta 3 años; sí requiere nuevo Dictamen Jurídico (3 glosario; 8.1.1.1 X; 8.1.1.2 X; 10.1 IV). Prioridad en el orden (8.1.2) |
| PSAHEM | Sí, refrendo y fondos concurrentes | Predio beneficiado el año inmediato anterior **con el mismo polígono**; documentación legal de hasta 3 años; fondos concurrentes CONAFOR con convenio plurianual (FO-PB-501-A, III a.2: «Año de convenio» y superficie) |
| RHF | Sí, simplificado | Solo Preservación de Reforestaciones Establecidas y RFI Modalidad dos, si la superficie y el PTRFI no cambian; reforestaciones de hasta 3 años previos (8.1.1.1 d); FO-PB-501-A pide superficie por año 2023, 2024 y 2025 |
| PS | Sí, como mantenimiento | Concepto II (mantenimiento) y III (navideñas): predios con apoyo del programa hasta tres años anteriores; FO-PB-501-A pide superficie por año 2023-2025 y año de establecimiento |
| MFS | **No hay refrendo** | Toda solicitud es nueva; quien ya fue beneficiario del **mismo concepto** es inelegible (8.1.1.3 c, línea 7517). Sí existen «Mantenimiento a la certificación» FSC (conceptos 13 y 14), que exigen el certificado previo |
| PEG | Sí, ratificación | Escrito de ratificación firmado por el órgano de representación vigente; lo aprueba el CASPEG (8.1.2 k; 9.4.3 b); si cambia el órgano, deja de ser Guardabosque (8.2) |

**Qué hacer.**

1. Datos de demostración de **2023, 2024 y 2025** (ejercicios cerrados) con solicitudes beneficiarias y su estado
   final: concluidas, con incumplimiento, canceladas, con documentación legal de distintas fechas. Uno por cada caso
   de la tabla y uno de cada caso negativo (incumplió; documentación de más de 3 años; polígono distinto en PSAHEM;
   MFS mismo concepto; órgano de representación vencido en PEG; aparece en el Listado de Incumplidas).
2. Al registrar, buscar por predio y CURP del titular las solicitudes anteriores del mismo programa y mostrar
   «Antecedentes»: folios, año, concepto, superficie, resultado, si concluyó y la fecha de su documentación legal.
3. Validar según la tabla (configurable en `formularios_programas.json`): ofrecer «refrendo / mantenimiento /
   preservación / fondos concurrentes / ratificación» **solo** cuando procede, y explicar con el numeral por qué no
   cuando no procede. En MFS, bloquear el mismo concepto ya apoyado.
4. Marcar «obra en PROBOSQUE» automáticamente en los requisitos cuya documentación está en el expediente anterior y
   tiene hasta 3 años (hoy se captura a mano: `_fila_requisito.html`, casilla «Obra en PROBOSQUE»), con enlace al
   documento anterior.
5. Llenar «Folios anteriores» de FO-PB-501-A y FO-PB-502 (Paso 03).

**Pruebas.** `test_hu_1_1_refrendo_<programa>_procede` y `…_no_procede` por cada renglón de la tabla, con el numeral en
el mensaje.

---

## 6. Fase 3 · Registro de la solicitud (HU-1.1)

### Paso 08 · Punto 5 · Número interior opcional

**Lo que ya se revisó.** `registrar.html` (línea 326) marca «Núm. interior *» y la validación exige el número o la
casilla «No tiene» (`formularios_dinamicos.py`, línea 730). Ver DEC-2.

**Qué hacer.** Quitar el asterisco y la casilla «No tiene»; validar solo longitud y caracteres; el FO-PB-502 generado
imprime «S/N» si va vacío. Aplicar igual a los domicilios del comisariado, segunda persona beneficiaria y
representante legal. Migrar datos: `sin_num_int = true` → número vacío.

**Pruebas.** `test_hu_1_1_numero_interior_opcional`, `test_hu_1_1_fo_pb_502_imprime_sn`.

### Paso 09 · Punto 3 · Varios grupos prioritarios

**Lo que ya se revisó.** Hoy se elige **uno** (`datos_solicitud["grupo_prioritario"]`, `formularios_dinamicos.py`,
línea 567 y 630). Los catálogos son distintos por formato y **así deben quedar** (no se juntan casillas):

- FO-PB-501-A (CC, PS, RHF, PSAHEM; `catalogo_generales.grupos_prioritarios`, 7 opciones): grupos de mujeres y/o
  pueblos indígenas; comunidad o grupo afromexicano; enfermedades crónico degenerativas; víctimas u ofendidas en
  delitos investigados o juzgados con perspectiva de género; repatriadas; mujeres cuidadoras de hijas e hijos menores
  de edad de mujeres privadas de su libertad por resolución judicial; ninguno.

- FO-PB-501-B (MFS; `grupos_prioritarios_501_b`, 8 opciones): separa «mujeres cuidadoras de hijas e hijos menores de
  edad» y «mujeres privadas de su libertad por resolución judicial».

**Qué hacer.**

1. Guardar `grupos_prioritarios` como lista; migración que convierte el valor único actual en lista de uno.
2. Interfaz moderna: casillas en forma de **chips** o tarjetas seleccionables (Bootstrap ya está en `vendor/`), con
   el texto exacto del formato; «Ninguno» es excluyente (al marcarlo se desmarcan los demás y viceversa).
3. Validar: cada clave en el catálogo del formato del programa; no «ninguno» junto con otro; al menos una opción.
4. Ajustar todo lo que leía el valor único: priorización (`datos/dictamen.json`), puntajes (criterios de grupos en
   PSAHEM y PEG), padrón, estadísticas (Paso 06) y el FO-PB-501 generado (marca cada casilla).

**Pruebas.** `test_hu_1_1_varios_grupos`, `test_hu_1_1_ninguno_es_excluyente`, `test_hu_1_1_grupos_del_formato_b`.

### Paso 10 · Punto 11 · Sugerencias a partir de la CURP

**Qué se puede extraer de una CURP de 18 caracteres** (estructura pública de RENAPO): fecha de nacimiento (posiciones
5-10, siglo por el carácter 17: dígito = antes de 2000, letra = 2000 en adelante), sexo (posición 11: H, M y X),
entidad de nacimiento (posiciones 12-13, «NE» = nacido en el extranjero) y el dígito verificador (posición 18). Las
letras iniciales permiten **comprobar** (no deducir) los apellidos y el nombre capturados.

**Qué hacer.**

1. `nucleo/curp.py`: validación de formato y dígito verificador, extracción y comprobación de iniciales (con las reglas
   de nombres compuestos, «MARIA»/«JOSE», preposiciones y palabras altisonantes que RENAPO sustituye por X).
2. Al salir del campo CURP (solicitante, comisariado, segunda persona beneficiaria, representante), proponer como
   **sugerencia** (texto gris o botón «Usar sugerencia») fecha de nacimiento, sexo, entidad de nacimiento y
   nacionalidad («Mexicana» si la entidad no es NE). Nunca sobrescribir lo que la persona ya escribió.
3. Si los apellidos o el nombre no coinciden con las iniciales, aviso (no bloqueo).
4. Sin consultar servicios externos (datos personales: regla 5 de `AGENTS.md`). La consulta a RENAPO queda fuera.

**Pruebas.** `test_nucleo_curp.py` (casos válidos, dígito erróneo, siglo 1900/2000, NE, sexo X), recorrido que
comprueba que la sugerencia no sobrescribe.

### Paso 11 · Punto 7 · Superficie mínima por programa

**Lo que ya se revisó.** Las reglas ya traen los mínimos y la validación del servidor existe
(`formularios_dinamicos.py`, línea 832, con `reglas.rango_superficie`): CC 1 a 200 ha; PS 0.5 a 150 ha (Concepto I
mínimo 1 ha; II y III 0.5 ha); RHF 0.5 ha sin máximo y cada polígono de al menos 0.25 ha; PSAHEM 20 ha (máximo 400
Cuenca Alta, 450 con FSC; 300 Cuenca Media y Baja); MFS 7 ha (10 ha según la fracción de requisitos, con rangos por
modalidad ETF: más de 7 a 95, más de 95 a 250, más de 250); PEG no usa superficie. Falta en la interfaz.

**Qué hacer.**

1. En el campo de superficie, `min`, `max` y `step` dinámicos según programa, concepto y condiciones (FSC), y el texto
   «Mínimo X ha (ROP numeral)» debajo; se actualiza al cambiar el concepto.
2. Error inmediato y bloqueo del envío si es menor al mínimo (el servidor sigue siendo la validación que manda).
3. Desglose por concepto o año (RHF, PS, CC): cada renglón con su mínimo cuando la regla lo fija por concepto.
4. Aplicar también al polígono subido (Paso 13) y al levantado en campo (Paso 19).
5. **Resolver la ambigüedad de MFS** (7 ha en 7.2 contra 10 ha en 8.1.1.2 fr. XI): ya está en `reglas/MFS.json` como
   `minima_ha_requisitos`; preguntar a PROBOSQUE cuál manda y mientras tanto aplicar el rango de la modalidad.

**Pruebas.** `test_hu_1_1_superficie_menor_al_minimo_<programa>` para los cinco programas con superficie.

### Paso 12 · Punto 4 · Solo los documentos que hay que subir, con los formatos A y B tal como son

**Lo que ya se revisó.** La lista de documentos sale de `reglas/<CLAVE>.json → requisitos` (26 en CC), no del formato.
Incluye condiciones que no son documentos (CC-REQ-01 nacionalidad, CC-REQ-03 designar segunda persona beneficiaria;
`sistema.json → ajustes_reglas.CC.requisitos_sin_documento`) y documentos que **genera el propio sistema** (Solicitud
Única FO-PB-501, FO-PB-502 y la declaratoria de no litigio, `formularios_programas.json → declaratorias_oficiales`).
La sección IV de los formatos (texto en las ROP desde la línea 12057 para el 501-A y desde la 12214 para el 501-B) es:

- **FO-PB-501-A** (11 casillas): 1 Identificación oficial (y comprobante de domicilio si no lo trae); 2 CURP; 3
  FO-PB-502; 4 Propiedad o posesión; 5 Ejidos y comunidades: acta de incorporación; 6 Ejidos y comunidades: acta de
  elección vigente o credenciales del RAN; 7 Personas jurídicas colectivas: legal constitución; 8 Representante
  legal; 9 Proyecto Técnico de RFI (RHF); 10 Registro de plantación o trámite (CC y mantenimiento de navideñas); 11
  Certificado de manejo forestal (PSAHEM). Nota: 1 a 8 para todos.

- **FO-PB-501-B** (13 casillas, con incisos): 1 Identificación; 2 CURP; 3 Propiedad o posesión; 4 Núcleos agrarios:
  acta de elección o credenciales RAN; 5 Núcleos agrarios: acta de incorporación; 6 Jurídico colectivas; 7
  Representante legal; 8 ETF: polígono en shapefile; 9 FSC grupal: oficio de autorización (PMF o DTU); 10 Cadena de
  custodia: a) autorización del centro de almacenamiento o código, b) carta de abastecimiento, c) croquis de la
  industria; 11 Mantenimiento FSC grupal: a) certificado; 12 Mantenimiento cadena de custodia: a) certificado; 13
  Declaración de servicios ecosistémicos: a) certificado FSC del predio.

**Qué hacer.**

1. Tabla de correspondencia `datos/formatos_documentos.json`: cada casilla de la sección IV (con su número e inciso
   **tal cual**, sin juntar las que están separadas aunque sean redundantes, p. ej. 5 y 6 del 501-A, o 10 a), b), c)
   del 501-B) → requisito(s) de `reglas/<CLAVE>.json` → condición de activación (tipo de persona, representante legal,
   modalidad o concepto, identificación sin domicilio, refrendo, FSC…).
2. La pantalla «Documentos» muestra **solo lo que hay que subir**, agrupado y numerado como el formato:
   - **No se muestran**: condiciones que el sistema valida con lo capturado (nacionalidad, segunda persona
     beneficiaria) ni documentos que el sistema genera (FO-PB-501, FO-PB-502, declaratoria): estos aparecen aparte,
     en «Documentos que genera el sistema», con botón para verlos y firmarlos.
   - Las casillas que no aplican al perfil capturado se **desactivan** (gris, con la razón: «Solo para núcleos
     agrarios») en lugar de desaparecer, para que la lista conserve la numeración del formato; las que aplican se
     activan al cambiar el tipo de persona, el concepto o la casilla de representante legal (HTMX, ya existe
     `campos_registro`).
   - Los documentos opcionales llevan la marca «Opcional».
3. En refrendo, las casillas que «obran en PROBOSQUE» (Paso 07) se muestran como cumplidas con enlace al documento
   anterior.
4. La validación del servidor usa la misma tabla: no se puede enviar si falta una casilla activa obligatoria; las
   desactivadas no se piden aunque llegue un archivo.

**Pruebas.** `test_hu_1_1_documentos_formato_a_<tipo_persona>`, `…_formato_b_<concepto>`, `test_hu_1_1_no_pide_lo_que_genera_el_sistema`,
`test_hu_1_1_casillas_separadas_del_formato`.

### Paso 13 · Punto 14 · El polígono se sube en «Documentos»

**Lo que ya se revisó.** Hoy el polígono (GeoJSON, KML o SHP; `recepcion/geometria.py`) se registra en otra pestaña,
«Ubicación» (HU-1.3), aparte de los documentos. Ver DEC-4.

**Qué hacer.**

1. En «Documentos», una casilla «Polígono del predio» (obligatoria en MFS-ETF por la casilla 8 del 501-B; opcional en
   los demás, donde lo fija la visita técnica) con la misma validación de `geometria.py` (formato, geometría válida,
   reglas geométricas, superficie mínima, municipio y Delegación) y vista previa en el mapa.
2. La pestaña «Ubicación» deja de pedir archivos: muestra el polígono vigente y su historial, y el levantado por el
   técnico (Paso 19).
3. Conservar lo que ya hace P-48 (el dibujo rechazado se conserva) y D-68 (formato de archivos).

**Pruebas.** `test_hu_1_1_poligono_en_documentos`, `test_hu_1_3_ubicacion_sin_carga_de_archivos`.

### Paso 14 · Punto 10 · Visor de archivos (HU-1.1)

**Qué hacer.**

1. Botón «Ver» en cada archivo cargado (antes y después de enviar) que abre un **modal**: PDF con el visor del
   navegador (`<iframe>` a la URL protegida de `nucleo:documento`, que ya pasa por permiso y `X-Accel-Redirect`);
   imágenes con zoom y giro; polígonos en mapa Leaflet con su tabla de coordenadas.
2. Antes de enviar, el archivo todavía no está en el servidor: vista previa local con `URL.createObjectURL`.
3. Sin bibliotecas externas en línea; si hace falta pdf.js, copiarlo a `estaticos/vendor/`.
4. El mismo visor se reusa en el expediente (Paso 21) y en el portal.

**Pruebas.** Recorrido `e2e/test_recorrido_hu_1_1_visor.py`: abre PDF, imagen y polígono; una persona sin permiso
recibe 403 en la URL del archivo.

### Paso 15 · Punto 9 · Avisos flotantes que llevan al primer error

**Lo que ya se revisó.** Ya hay mensajes flotantes (`estaticos/js/mensajes.js`, `avisos.js`;
`test_nucleo_mensajes_flotantes.py`) y P-48 los usó en el polígono. Los errores del registro llegan como lista
(`_respuesta_errores_registro_ajax`), no siempre ligados a su campo.

**Qué hacer.**

1. Que el servidor devuelva los errores **por campo** (`{campo: [mensajes]}`) además de los generales.
2. Un componente único: aviso flotante con el resumen («Hay 3 datos por corregir») y la lista de errores como
   enlaces; al cargar, **desplaza y enfoca el primer campo con error**, lo marca con `is-invalid` y su mensaje debajo, y
   abre la pestaña o el acordeón que lo contiene.
3. Validación en el navegador (HTML5 + reglas del Paso 16) antes de enviar, con el mismo componente.
4. Accesible: `role="alert"`, `aria-invalid`, `aria-describedby`; no desaparece solo mientras haya errores.
5. Aplicarlo a todos los formularios (registro, dictamen, contrato, pagos, portal), no solo al registro.

**Pruebas.** `test_nucleo_mensajes_flotantes.py` ampliado; recorrido que comprueba el foco en el primer campo con error.

### Paso 16 · Punto 8 · Todas las validaciones, nada truena

**Qué hacer.**

1. Inventario en `documentacion/5_seguimiento/VALIDACIONES.md`: cada campo de cada formulario con su formato del
   documento oficial (FO-PB-501-A/B, 502, PEG), tipo, longitud, obligatoriedad, condición y numeral. Ejemplos: CURP 18
   con dígito verificador; RFC 12/13; código postal 5 dígitos y del Estado de México cuando aplica; teléfono 10
   dígitos; correo; fechas (nacimiento en el pasado, vigencias no vencidas a la fecha de recepción); superficies con
   hasta 4 decimales y mayores que cero; RFN del prestador (libro, tipo, volumen, número, año); montos.
2. El servidor valida todo (la validación del navegador es solo ayuda). `max_length` en todo texto libre.
3. **Prueba de robustez**: una prueba que recorre **todas** las rutas POST del sistema y manda cuerpos vacíos,
   tipos equivocados, textos de 10 000 caracteres, fechas imposibles, decimales con coma, archivos vacíos o con
   extensión falsa y HTML/JS; espera 200/302/400/403 y nunca 500 ni excepción en el registro. Se puede usar
   `hypothesis` en `requirements-pruebas.txt` (solo pruebas, no producción).
4. Revisar las respuestas HTMX parciales (P-47) para que un error no deje el formulario a medias.

**Pruebas.** `test_nucleo_robustez_formularios.py` y las de cada campo nuevo.

---

## 7. Fase 4 · Flujo y roles operativos

### Paso 17 · Punto 16 · Flujo: registro → acuse → visita → constancia de visita

**Lo que ya se revisó.** Hoy, en la Delegación: registro (con documentos completos o aviso de faltantes, R-1/D-58),
revisión de requisitos (HU-1.2), polígono en «Ubicación» (HU-1.3), visita asignada a un técnico del catálogo
(`VisitaCampo`: fecha, lugar de reunión, resultado, minuta) y envío a la Dirección. El comprobante de recepción del
FO-PB-501-A (ROP, línea 12052) ya trae «Lugar de reunión y fecha para visita técnica de campo», o sea, **las ROP ya
encadenan acuse y cita de visita**.

**Flujo nuevo.**

| # | Paso | Quién | Qué queda en el expediente |
| --- | --- | --- | --- |
| 1 | Registro con documentos (Pasos 08-16) | Delegación (ventanilla) | Solicitud, documentos, FO-PB-501 y 502 generados |
| 2 | Acuse (comprobante de recepción) con **cita de visita**: fecha, lugar de reunión y técnico asignado | Delegación (automático al completar) | Acuse con folio de solicitud |
| 3 | Visita técnica | Técnico de campo (Paso 19) | Puntos, polígono, fotos |
| 4 | **Constancia de visita técnica** generada | Sistema, firmada por el técnico | PDF con coordenadas, polígono (GeoJSON/KML/SHP), fotos y resultado |
| 5 | Sigue el trámite: validación de la Dirección, dictámenes, Comité… | Como hoy | — |

**Qué hacer.**

1. `datos/flujo_tramite.json`: estados `visita_programada` y `visita_realizada` (o subestados de `recibida`) con sus
   transiciones; la Delegación solo envía a la Dirección con constancia de visita «verificada» (hoy
   `exigir_visita_verificada: antes_de_dictamen`: moverlo a «antes de enviar», configurable).
2. La asignación de técnico y fecha se pide al emitir el acuse; si no hay técnico disponible, el acuse sale con «fecha
   por confirmar» y el expediente queda en la cola de asignación (Paso 18).
3. PEG no tiene visita de polígono: su flujo omite los pasos 3 y 4 (configurable por programa).
4. Quitar de la Delegación lo que ahora hace el técnico (levantar el polígono en ventanilla). Ver Paso 30.

**Pruebas.** `test_hu_1_3_flujo_registro_acuse_visita_constancia`, `test_hu_1_2_no_envia_sin_constancia`, PEG sin visita.

### Paso 18 · Punto 18 · Asignación de expedientes y filtros (HU-8.5)

**Qué hacer.**

1. Modelo `Asignacion`: expediente, etapa (recepción, visita, validación, dictamen técnico, dictamen jurídico,
   verificación, revisión de reportes…), unidad, persona responsable, asignada por, fecha, vigente, motivo de
   reasignación. Un expediente tiene una asignación vigente por etapa.
2. Formas de asignar (configurable por unidad en `datos/asignacion.json`): **manual** por el titular; **automática
   equitativa** (a quien tenga menos expedientes abiertos de esa etapa, desempate por el que lleva más tiempo sin
   recibir uno; respeta los programas del técnico, `Tecnico.programas`, y su Delegación); **tomar de la cola** (la
   persona toma el siguiente).
3. Bandeja con pestañas «Mis pendientes», «Sin asignar» (titular) y «De mi unidad» (titular), y **filtros** combinables
   en la URL: recientes, antiguos, etapa, programa, municipio, plazo por vencer o vencido, prioridad, asignado a.
   Orden por defecto: plazo más próximo. Paginación.
4. El titular ve la carga de cada persona y puede reasignar con motivo; queda en la trazabilidad.
5. Avisos de plazo (`nucleo/avisos.py`) dirigidos a la persona asignada, no a toda la unidad.

**Pruebas.** `test_hu_8_5.py`: reparto equitativo con 3 personas y 10 expedientes, reasignación con motivo, filtros,
una persona solo ve lo suyo, trazabilidad.

### Paso 19 · Punto 13 · Interfaz del técnico de campo (HU-8.6)

**Qué se pidió.** El técnico ve solo sus pendientes y lo necesario; ve el mapa, marca puntos, ve coordenadas, genera
el archivo que valida que el terreno coincide y adjunta fotos y lo que deba entregar.

**Fundamento.** Diagnóstico Técnico y visita técnica con personal de la Delegación (glosario de RHF, «Diagnóstico Técnico», ROP línea 2595;
obligación de «acudir a la visita técnica» en PSAHEM, línea 2011, y en RHF, línea 3266); en MFS, RHF y PSAHEM
puede intervenir un prestador o asesor externo con RFN (`formularios_programas.json → nota_rfn`).

**Qué hacer.**

1. Vista `/campo/` para el rol `tecnico_campo`, pensada para teléfono: lista «Mis visitas» (fecha, lugar de reunión,
   predio, municipio, programa, distancia), y por visita solo: datos de contacto necesarios, superficie solicitada,
   polígono o croquis presentado, municipio, requisitos técnicos del programa (Paso 24) y lo que debe entregar.
2. **Mapa** (Leaflet + Leaflet-Geoman, ya en `vendor/`): capa del municipio, polígono declarado, capa base satelital
   configurable; marcar vértices tocando el mapa **o** con «Agregar mi ubicación» (`navigator.geolocation`, con
   precisión mostrada); tabla editable de coordenadas en grados decimales y UTM zona 14N; cerrar el polígono;
   superficie calculada; comparación con lo declarado (umbral de `visita_campo.umbral_diferencia_superficie_pct`, hoy
   10 %), traslapes y reglas geométricas (`geometria.py`).
3. **Fotos de evidencia**: varias por visita, con fecha, hora y coordenadas (de EXIF o del dispositivo), descripción;
   tamaño máximo y compresión en el navegador (almacenamiento limitado, regla 10).
4. Resultado de la visita (verificado / no verificado / reprogramar) y observaciones.
5. Al cerrar la visita se **generan**: el polígono en GeoJSON, KML y SHP (zip) y la **Constancia de visita técnica**
   (PDF con encabezado, Paso 21): datos del predio, fecha, técnico, tabla de coordenadas, superficie, comparación,
   mapa, fotos y firma. Se adjuntan al expediente y el polígono queda vigente (`Poligono.vigente`).
6. Guardado local en el navegador mientras no hay señal y envío al recuperarla (opcional, si no complica: marcar
   como mejora si no cabe).
7. El prestador externo con RFN no tiene cuenta en esta fase: su polígono entra por «Documentos» (Paso 13). Anotar
   como posible mejora.

**Pruebas.** `test_hu_8_6.py`: solo ve sus visitas, genera los tres formatos de polígono con la superficie correcta,
rechaza polígono inválido o bajo el mínimo, la constancia trae coordenadas y fotos; recorrido de navegador en
tamaño móvil.

### Paso 20 · Punto 13 · Interfaz del verificador de cumplimiento (HU-8.7)

**Lo que ya se revisó.** HU-4.2 «Verificación en campo» existe para la Delegación (superficie verificada, porcentaje,
caso fortuito, segunda ministración proporcional), con formatos de prueba en
`datos_prueba_programas/PS|RHF/complementarios/formato_verificacion_campo_*.pdf`.

**Qué hacer.**

1. Vista `/verificacion/` para el rol `verificador`: solo sus verificaciones asignadas (Paso 18), con lo comprometido
   por la persona beneficiaria (FO-PB-520-B en CC, PTRFI en RHF, concepto y superficie en PS, Bitácora o entregables
   en MFS, actividades del contrato) y lo que debe entregar.
2. Lista de comprobación de lo acordado (cumplido / parcial / no cumplido / no aplica, con cantidad o porcentaje),
   superficie verificada en mapa (reusa el componente del Paso 19), sobrevivencia cuando la regla la pide, fotos de
   evidencia y observaciones.
3. Genera el **Acta de verificación en campo** (PDF con encabezado) y alimenta HU-4.2 (pago proporcional,
   incumplimientos de HU-6.2).

**Pruebas.** `test_hu_8_7.py` y ampliar `test_hu_4_2.py`.

### Paso 21 · Punto 17 · Expediente digital y documentos con formato (HU-8.8)

**Lo que ya se revisó.** Los documentos se guardan como `Documento` con tipo (`TipoDocumento`: requisito, acuse,
polígono, dictamen, sesión, formalización, oficio de pago, comprobante de cuenta, otro; `nucleo/models.py`, línea
668), repartidos en pestañas. Documentos que hoy emite el sistema: acuses, aviso de faltantes, dictamen técnico y
jurídico, acta, contrato, vale de planta, oficio de solicitud de pago, requerimiento de reintegro, informe anual. Los
formatos oficiales que faltan son I-1 a I-4 y no están disponibles: se usan los estándar.

**Inventario de constancias por etapa** (revisado contra la mecánica operativa de las ROP; ✓ existe, ✗ falta):

| Etapa | Documento | Estado |
| --- | --- | --- |
| Recepción | Comprobante de recepción (FO-PB-501, hoja de acuse) | ✓ |
| Recepción | Aviso de documentación faltante | ✓ |
| Visita | **Constancia de visita técnica** / Diagnóstico Técnico | ✗ (Paso 19) |
| Visita | Minuta de visita (hoy archivo libre en `VisitaCampo.minuta`) | ✗ formato |
| Validación | Constancia de validación del expediente | ✗ |
| Dictamen | Dictamen técnico y jurídico | ✓ |
| Comité | Convocatoria, orden del día, acta y acuerdos | ✓ |
| Resultados | Notificación de resultado y cita a firma | ✓ |
| Contrato | Contrato de Adhesión | ✓ |
| Planta | Vale de planta y salidas | ✓ |
| Pagos | Oficio de solicitud de pago, comprobante | ✓ |
| Verificación | **Acta de verificación en campo** | ✗ (Paso 20) |
| Ejecución | Informe Final (FO-PB-509-A), reportes mensuales PEG | ✗ formato (I-2, I-3) |
| Cierre | Constancia de conclusión / finiquito del apoyo | ✗ |
| Seguimiento | Requerimiento de reintegro, cancelación | ✓ |

**Qué hacer.**

1. Ícono **«Expediente»** (carpeta) en el encabezado de cada expediente, visible para todos los roles con acceso y
   para la persona beneficiaria en el portal (solo lo suyo): árbol por etapa con **todo** lo adjuntado y generado
   (fecha, quién, tipo, versión), visor del Paso 14, descarga del expediente completo en ZIP con índice en PDF.
2. Agregar a `TipoDocumento`: `constancia_visita`, `minuta`, `reporte`, `acta_verificacion`, `constancia_validacion`,
   `constancia_conclusion`, `evidencia_foto`.
3. **Plantilla estándar** para todo documento generado (`plantillas/documentos/_base_pdf.html`): encabezado con
   «Protectora de Bosques del Estado de México», unidad que emite, **título del documento** (qué es), clave del
   formato si es oficial, folio de solicitud, fecha y hora local, número de página, y pie con el folio del documento y
   su verificación (los acuses ya tienen verificación). Reemplazar los encabezados actuales para que todos se vean
   iguales.
4. Formato estándar para minutas, reportes, FO-PB-520-B y FO-PB-509-A (I-1 a I-4 no están disponibles): datos
   generales, asistentes, asuntos, acuerdos, compromisos con responsable y fecha, firmas, y la leyenda «versión del
   sistema» en los que llevan clave oficial. Si PROBOSQUE entrega el oficial, se reemplaza y se anota en la bitácora.
5. Los documentos que suben las personas también llevan una hoja de identificación al ver o descargar el
   expediente completo (qué requisito cumplen y de qué casilla del formato).

**Pruebas.** `test_hu_8_8.py`: el ícono lista documentos de todas las etapas, cada PDF generado tiene título,
folio y fecha (revisión con `paginas_pdf.py`), el portal solo muestra los de la persona.

### Paso 22 · Punto 23 · Comentar solo lo que no se aprueba

**Lo que ya se revisó.** En la revisión de requisitos (`_fila_requisito.html`) el campo «Observaciones» se ofrece
siempre; en la validación de la Dirección, `ObservacionValidacion.observacion` dice «en los válidos, la nota de la
revisión» (`recepcion/models.py`).

**Qué hacer.** El campo de comentario solo aparece (y solo se acepta en el servidor) cuando el estado es «Faltante»,
«No cumple» o «No válido», y ahí es **obligatorio**. Al aprobar se limpia lo escrito. Los comentarios históricos se
conservan. Aplicarlo igual a la revisión de comprobaciones y reportes (HU-4.1, HU-4.3) y a cualquier lista de revisión
nueva (Pasos 20 y 28).

**Pruebas.** `test_hu_1_2_sin_comentario_al_aprobar`, `test_hu_1_4_comentario_obligatorio_al_rechazar`.

### Paso 23 · Punto 24 · No modificar un paso anterior sin autorización (HU-8.9)

**Qué hacer.**

1. Cada etapa cerrada queda **bloqueada** (hoy el bloqueo depende del estado: `ESTADOS_EDITABLES_DELEGACION`,
   `recepcion/servicios.py`, línea 32; generalizarlo a todas las etapas).
2. Botón «Solicitar corrección» en la etapa bloqueada: qué se quiere cambiar y por qué. La solicitud llega al
   **titular** de la unidad responsable de esa etapa (DEC-7, `D-75`), que autoriza o rechaza con motivo.
3. La autorización abre **solo** esa etapa por un tiempo o hasta guardar; los pasos posteriores que dependen de ella
   se marcan «por revisar» (p. ej., si cambia la superficie, el dictamen técnico se debe reconfirmar).
4. Todo queda en la trazabilidad con valores anteriores y nuevos.

**Pruebas.** `test_hu_8_9.py`: sin autorización no se puede editar, con autorización sí y solo esa etapa, rechazo con
motivo, trazabilidad.

---

## 8. Fase 5 · Dictamen y Comité

### Paso 24 · Punto 21 · Dictamen técnico dinámico

**Lo que ya se revisó.** `dictamen/tecnico.py → lista_verificacion` (línea 35) muestra **todos** los criterios de
elegibilidad técnica, **todos** los supuestos de inelegibilidad y **todos** los criterios de selección del programa,
sin importar el perfil (en PSAHEM son 15 + 14 + 21). En las reglas solo MFS trae el concepto de cada criterio; los
demás no tienen a qué modalidad, tipo de persona o condición aplican.

**Qué hacer.**

1. Archivo `datos/aplicabilidad_criterios.json` (interpretación del sistema, no se toca `reglas/`): por programa y por
   criterio (identificado por su numeral y línea), a qué aplica: `modalidades`, `tipos_persona`, `condiciones`
   (refrendo, representante legal, FSC, fondos concurrentes, cuenca, ANP…), y si lo comprueba el sistema
   (`automatico`: superficie, traslape, municipio, Listado de Incumplidas, visita verificada). Revisar criterio por
   criterio contra el texto de las ROP y anotar el numeral.
2. `lista_verificacion` filtra con ese archivo y el perfil del expediente; lo automático se muestra ya resuelto con
   su evidencia; lo demás se marca **Cumple / No cumple / No aplica** (los tres, siempre; «No aplica» requiere razón
   breve).
3. Un criterio de inelegibilidad marcado «No cumple» o un automático fallido impide el dictamen factible (como hoy
   la visita no verificada).

**Pruebas.** `test_hu_2_1_lista_segun_perfil_<programa>` (al menos un perfil por modalidad), `test_hu_2_1_no_aplica_requiere_razon`.

### Paso 25 · Puntos 22 y 26 · Criterios de priorización

**Lo que ya se revisó.** Los criterios de selección entran al dictamen como «informativo» con o sin puntaje (línea
53 de `tecnico.py`). Según `datos/dictamen.json → priorizacion`: PSAHEM y PEG ordenan por **puntaje** (tablas en las
ROP); CC ordena por reforestaciones y refrendos; PS, RHF y MFS por fecha y hora de registro, porque sus ROP no traen
tabla de puntos (aunque MFS sí trae 58 criterios de selección, 52 con `puntaje`: revisar si se usan).

**Qué hacer (DEC-5, `D-73`: aceptada).**

1. Clasificar cada criterio en `aplicabilidad_criterios.json` como `puntaje`, `preferencia` o `informativo`.
2. `puntaje`: campo numérico con **marcador del valor esperado** (`placeholder="0, 5 o 10 puntos"` según las opciones
   de la tabla) y validación actual (`validar_puntos_criterio`).
3. `preferencia`: Cumple / No cumple / No aplica; alimenta el orden propuesto (Paso 27).
4. `informativo` que no se usa: se quita de la captura y se muestra en un desplegable «Consulta» con su texto y
   numeral.
5. Resolver MFS: si sus puntajes no se usan para ordenar, documentarlo; si se usan, pasarlo a `puntaje_programas`.

**Pruebas.** `test_hu_2_1_criterio_con_puntaje_tiene_marcador`, `test_hu_2_1_informativo_no_se_captura`.

### Paso 26 · Punto 25 · Por qué es o no factible

**Lo que ya se revisó.** Ya existe en parte: el dictamen exige un `motivo` (`dictaminar`, `tecnico.py`, línea 319) y el
PDF del dictamen lo imprime. No hay una fundamentación estructurada.

**Qué hacer (solo lo que falta).** Sección «Fundamentación de la factibilidad» generada a partir de la lista: criterios
que no cumple (con numeral), resultados automáticos (superficie, traslapes, visita) y el motivo escrito; si es
factible, los criterios cumplidos principales. Se muestra en la pantalla, en el PDF, en el listado preliminar y en el
expediente del Comité. Lo mismo para el dictamen jurídico.

**Pruebas.** `test_hu_2_1_pdf_trae_fundamentacion`.

### Paso 27 · Punto 27 · Programación de expedientes en las sesiones del Comité (HU-8.10)

**Qué se pidió y cómo se aclaró (DEC-6, `D-74`).** Un mecanismo que decida **a qué sesión del Comité va cada
expediente**, según su importancia, su antigüedad, la importancia del programa y su tamaño, con tiempo límite, para que
la carga se reparta equitativamente entre las sesiones. No se reparten expedientes entre integrantes.

**Lo que ya se revisó.** Hoy una sesión de aprobación toma **todos** los expedientes «dictaminada» del ejercicio
(`dictamen/aprobacion.py → candidatas`, línea 53) y los ordena por priorización (`clave_orden`: puntaje en PSAHEM y
PEG; reforestaciones y refrendos en CC; fecha y hora de registro en PS, RHF y MFS; `datos/dictamen.json →
priorizacion`). La sesión la crea la Secretaría Técnica (`dictamen/sesiones.py → crear_sesion`) con la anticipación de
las ROP (tres días hábiles para ordinarias en CC; cinco en el CASPEG). Cada programa tiene su propio órgano
(`reglas/catalogos.json → comites`: Comité de cada programa, Comité Técnico del FIPASAHEM, CASPEG).

**Restricción de las ROP que manda sobre todo lo demás.** Cuando el recurso no alcanza, los apoyos se asignan en orden de
prioridad (puntaje o preferencia de las ROP). Si un expediente de mayor prioridad se deja para una sesión posterior,
podría quedarse sin recurso frente a uno de menor prioridad aprobado antes. Por eso, **dentro de un mismo programa y
ejercicio, ningún expediente se programa en una sesión anterior a la de otro ya dictaminado con mayor prioridad
según las ROP**. La ponderación decide el reparto entre sesiones, nunca invierte el orden que fijan las reglas.

**Diseño.**

1. **Puntuación de programación** (0 a 100), configurable en `datos/dictamen.json → programacion_sesiones` (pesos por
   omisión entre paréntesis; el administrador los cambia sin tocar código):
   - Importancia según las ROP (40): puntaje normalizado en PSAHEM y PEG; preferencias cumplidas en CC, PS y RHF (Paso
     25); en MFS, según cómo quede clasificado en el Paso 25 (DEC-5).
   - Urgencia por antigüedad y plazo (30): días hábiles desde que quedó dictaminado y cercanía a la fecha límite del
     programa (plazo de dictaminación o de publicación de resultados de `reglas/<CLAVE>.json → plazos`). Un expediente
     a 5 días hábiles o menos de su límite sube al máximo.
   - Importancia del programa (15): tabla por programa y ejercicio que fija el administrador (por omisión, igual para
     todos).
   - Tamaño (15): superficie o monto solicitado, normalizado dentro del programa.
   - Desempate: fecha y hora de registro (como hoy).
2. **Sesiones con capacidad.** Al crear una sesión, la Secretaría Técnica indica cuántos expedientes caben (por omisión,
   configurable por programa) y el recurso disponible.
3. **Asignación automática.** «Programar expedientes» llena las sesiones abiertas del programa, de la más próxima a la
   más lejana, con la cola ordenada por la puntuación y respetando la restricción de las ROP y la capacidad. Reparto
   equitativo: si hay varias sesiones antes del límite, se equilibra el número de expedientes (o la superficie) entre
   ellas. La Secretaría puede mover un expediente a otra sesión con motivo, siempre que no rompa la restricción; queda
   en la trazabilidad.
4. **Tiempo límite.** Cada expediente tiene su fecha límite de sesión (el plazo de las ROP del programa). Si no cabe en
   ninguna sesión antes de su límite, el sistema avisa a la Secretaría Técnica en el panel «Por vencer» para que
   convoque una sesión extraordinaria (sin cambiar estados, como los avisos de hoy, P-08).
5. **Lo que no cambia.** La sesión de aprobación sigue armando sus listados con `proponer_listados`, pero solo con los
   expedientes programados en ella; el acta sigue siendo la resolución (HU-2.3) y el ajuste del Comité sigue con su
   constancia.
6. **Vista** «Programación de sesiones»: cola con la puntuación desglosada (para que se vea por qué va primero),
   sesiones con su ocupación y su recurso, y expedientes en riesgo de vencer.

**Archivos.** `dictamen/aprobacion.py` (`candidatas` filtra por la sesión), `dictamen/sesiones.py`, módulo nuevo
`dictamen/programacion.py`, modelo `ProgramacionSesion` (expediente, sesión, puntuación y su desglose, quién y cuándo,
motivo si se movió a mano), `datos/dictamen.json`, plantillas de `dictamen/`.

**Pruebas.** `test_hu_8_10.py`: la puntuación sigue los pesos configurados; un expediente con mayor prioridad de las ROP
nunca queda en una sesión posterior a otro de menor prioridad del mismo programa; la capacidad se respeta y el reparto
entre sesiones es equilibrado; el que no cabe antes de su límite genera aviso; mover a mano con motivo queda en la
trazabilidad; la sesión solo propone listados con sus expedientes programados.

---

## 9. Fase 6 · Seguimiento y notificaciones

### Paso 28 · Punto 28 · Reportes periódicos de la persona beneficiaria (HU-8.11)

**Lo que ya se revisó (ROP y sistema).** Solo **PEG** pide reportes **mensuales** (8.1.7 l, «en formato
preestablecido», en la Delegación; 7.2.1; suspensión temporal por no entregarlos, 8.1.9.1; cancelación por no
presentar tres informes de manera continua, línea 8838; revisión mensual a partir de la firma, línea 9537). Las ROP no
publican el calendario ni el formato (I-3, no disponible; `reglas/PEG.json → periodos_reportes` lo marca derivado). Otros entregables:
PSAHEM, informe final con comprobación de gastos (8.1.7 fr. XVII); CC, Informe Final FO-PB-509-A y FO-PB-520-B; MFS,
Bitácora (8.1.7 m); PS y RHF, aviso de término y verificación. El sistema ya recibe reportes por el portal y en
ventanilla (HU-4.1), los revisa la Delegación y los evalúa la Dirección de Protección Forestal con validación del
CASPEG (HU-4.3).

**Qué hacer.**

1. Motor genérico de **obligaciones periódicas** configurado por programa en `datos/ejecucion.json`
   (`obligaciones_periodicas`): tipo (reporte mensual, informe final, bitácora, aviso), periodicidad (mensual,
   trimestral, única), desde qué hito (firma del contrato), fecha límite de cada periodo, formato (plantilla de
   captura con campos), quién revisa y si requiere evaluación de un órgano (CASPEG). Arranca con PEG mensual y los
   informes finales de CC y PSAHEM; queda listo para otros programas sin cambiar código.
2. **Portal**: al consultar su folio, la persona ve sus periodos (entregado, por entregar, vencido, devuelto) y
   captura el reporte en un **formulario** (actividades del 8.1.7 g, h, j, m: recorridos, incendios, tala, plagas,
   cambio de uso de suelo…, con fechas, lugares y fotos), además de poder adjuntar el formato firmado. Puede
   **actualizar** un reporte devuelto o aún no revisado.
3. **Monitoreo** para la Delegación y la Dirección: tablero por programa con semáforo por persona y mes, reportes por
   revisar, devoluciones (comentario solo al devolver, Paso 22), y avisos automáticos: un mes sin reporte →
   señalamiento de suspensión temporal (8.1.9.1); tres seguidos → propuesta de cancelación (HU-6.2), siempre como
   propuesta que decide la unidad.
4. El formato del reporte es estándar (Paso 21) y el calendario es el supuesto de la sección 3.2 (un reporte por mes
   desde el mes de la firma; fecha límite configurable, por omisión el quinto día hábil del mes siguiente).

**Pruebas.** `test_hu_8_11.py`: periodos generados desde la firma, captura y corrección en el portal, devolución con
comentario, tres faltas seguidas generan propuesta de cancelación; ampliar `test_hu_4_1.py` y `test_hu_4_3.py`.

### Paso 29 · Punto 20 · Notificar solo cuando algo está mal

**Lo que ya se revisó.** Notificaciones formales (`nucleo/notificaciones.py → emitir_notificacion`) se emiten por:
faltantes, resultados, cita a firma, pagos y cheques, devolución de comprobaciones y reportes, omisiones,
cancelación, requerimiento, prórroga. Hay además el correo del aviso de faltantes (R-1, D-58) y el acuse automático al
completar.

**Qué hacer (DEC-3).**

1. Tabla `datos/notificaciones.json`: cada evento con `negativo` o `positivo` y, si es positivo, el numeral de las ROP
   que obliga a notificarlo. Solo se notifica lo negativo y lo positivo obligatorio (resultados, cita a firma, aviso
   de pago o cheque).
2. Quitar los avisos de «todo bien» que no exige ninguna regla (por ejemplo, «reporte aceptado», «comprobación
   revisada sin observaciones», «validación sin observaciones») de correo y notificación formal; el portal sigue
   mostrando el estado al consultar el folio (consulta, no aviso).
3. Revisar el correo de R-1 para que también siga esta tabla.

**Pruebas.** `test_nucleo_notificaciones.py` ampliada: un evento positivo no obligatorio no genera notificación ni
correo; uno negativo sí.

### Paso 30 · Punto 15 · Quitar lo redundante

**Qué hacer.** Con todo lo anterior hecho, matriz `documentacion/5_seguimiento/MATRIZ_PASOS_Y_ACTORES.md`: cada paso del
trámite × quién lo hace × qué captura. Candidatos ya identificados:

- Levantar el polígono en ventanilla (lo hace el técnico, Paso 19).
- Pestaña «Ubicación» como carga de archivos (pasa a Documentos, Paso 13).
- Revisión de requisitos de la Delegación duplicada con la de la Dirección cuando el registro ya exige documentos
  completos (R-1): conservar la validación de la Dirección (HU-1.4, la piden las ROP) y reducir la de la Delegación a
  la integración en ventanilla.

- Captura de minuta de visita como archivo libre (la sustituye la constancia generada).
- Avisos y notificaciones positivas (Paso 29).
- Puntaje o criterios que nadie usa (Paso 25).

Cada eliminación: confirmar que ninguna regla la exige, que no se pierden datos (migración que conserva lo
histórico) y anotarla en la bitácora como decisión.

---

## 10. Paso 31 · Auditoría, pruebas, flujo de prueba por programa, commit y subida

El detalle de este paso, con el caso de cada programa, está en
[`TAREA_AUDITORIA_MEJORAS.md`](TAREA_AUDITORIA_MEJORAS.md) (y su PDF). Resumen:

1. **Auditoría por punto**: tabla con los 28 puntos, cómo se cumple, prueba que lo demuestra y captura. Guardarla en
   `documentacion/5_seguimiento/AUDITORIA_MEJORAS_OPERACION.md` y su PDF.
2. **Batería completa**: `docker compose --profile pruebas run --rm pruebas` (rápidas, navegador y migraciones),
   `makemigrations --check`, `test_nucleo_volumen.py` y la Calculadora. Correrla **de día** (las pruebas de fecha fallan
   de noche, AGENTS.md sección 4) y con `PDF_REAL=1` antes de cerrar.
3. **Flujo de prueba nuevo por programa** (CC, MFS, PS, RHF, PSA y PEG), en `datos_prueba_programas/<PROGRAMA>/` con
   `herramientas/generar_datos_prueba_programas.py`: **un solo caso por programa que recorra toda su funcionalidad**,
   incluidos los caminos de error, en este orden:
   1. Consultar la convocatoria pública y su ficha (Paso 05) y el histórico (Paso 06).
   2. Intentar registrar en una Delegación que no corresponde → bloqueo con la leyenda (Paso 04).
   3. Registrar con superficie bajo el mínimo → error y foco en el campo (Pasos 11 y 15).
   4. Registrar **con un archivo faltante** → aviso de faltantes con plazo; completar → acuse con cita de visita
      (Pasos 12 y 17).
   5. Subir un archivo con formato equivocado y un polígono inválido → rechazo (Pasos 13 y 16); verlos con el visor
      (Paso 14).
   6. CURP con sugerencias, varios grupos prioritarios, sin número interior (Pasos 08-10).
   7. Visita del técnico desde su vista: puntos, coordenadas, fotos, constancia (Paso 19).
   8. Validación de la Dirección con un documento rechazado y comentario; reintento (Paso 22).
   9. Solicitar corrección de un paso anterior: rechazo y luego autorización (Paso 23).
   10. Dictamen técnico con su lista según el perfil y fundamentación; jurídico (Pasos 24-26).
   11. Programación en sesiones del Comité: cola ponderada, un expediente que no cabe antes de su límite y sesión (Paso 27).
   12. Contrato, pagos, verificación de cumplimiento con fotos (Paso 20), reportes (PEG mensuales con uno devuelto y
       uno vencido; informe final en CC y PSAHEM) (Paso 28).
   13. Solo llegan notificaciones de lo que está mal y las obligatorias (Paso 29).
   14. Expediente completo descargado (Paso 21); cierre y estadísticas (Paso 06).
   15. Un caso de seguimiento de año anterior que procede y otro que no (Paso 07).
   Cada programa con su `FLUJO_PRUEBA.md`, su guía de llenado en PDF y sus archivos en carpetas numeradas en el orden
   de llenado, como hoy (G-10, G-11).
4. **Documentación**: `sistema/README.md` (usuarios nuevos, rutas públicas), `MANUAL_DE_USUARIO.md`,
   `GUIA_DE_INICIO.md`, `modelo_datos.md`, diseño de persistencia, modelo relacional, propuesta, `CAMBIOS_HU.md`,
   `PREGUNTAS_PENDIENTES_PROBOSQUE.md`, bitácora y avance.
5. **Commit** (solo los archivos propios) y **subir la rama** `mejoras-operacion` (`git push origin mejoras-operacion`,
   sin `--force`). Avisar en el tablero con los resultados de la batería.

---

## 11. Fuentes revisadas

**Repositorio** (rama `integracion-procesos-3fn`, `ac5682c`): `AGENTS.md`, `AVANCE.md`, `BITACORA.md`,
`PREGUNTAS_PENDIENTES_PROBOSQUE.md`, `sistema/README.md`, `sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt`
(Gaceta del Gobierno del 27-ene-2026: Convocatoria, ROP de los programas, FO-PB-501-A v15, FO-PB-501-B v6, FO-PB-502
v14), `sistema/reglas/*.json`, `sistema/datos/*.json`, `recepcion/` (servicios, formularios dinámicos, vistas,
plantillas), `dictamen/tecnico.py`, `nucleo/models.py`, `nucleo/notificaciones.py`, `portal/`.

**Sitio público de PROBOSQUE** (consultado el 8-dic-2026; https://probosque.edomex.gob.mx/convocatorias y
https://probosque.edomex.gob.mx/historico). Prefijo de los archivos:
`https://probosque.edomex.gob.mx/sites/probosque.edomex.gob.mx/files/files/`.

| Año | Documentos | Ruta (bajo el prefijo) |
| --- | --- | --- |
| 2026 | Convocatoria general (PSAHEM, RHF, CC, PS, MFS) | `convocatorias/2026/Convocatoria2026.pdf` |
| 2026 | FO-PB-501 A, FO-PB-501 B y FO-PB-502 (DOCX) | `convocatorias/2026/FO-PB-501ASolicitudUnica2026-3.docx`, `…/FO-PB-501BSolicitudUnica2026-3.docx`, `…/FO-PB-502RegInfoDelSolicYOBenef2026.docx` |
| 2026 | ROP de CC, MFS, PSAHEM, PS y RHF | `convocatorias/2026/CaptCarbono/ROCapturandoCarbono2026.pdf`, `…/MFS/ROManejoFtalSustentable2026.pdf`, `…/PASAHEM/ROServiciosAmbHidrologicos2026.pdf`, `…/PlanSust/ROPlantacionesSustentables2026.pdf`, `…/RestHidrologicoFtal/RORestHidrolgico-Ftal2026.pdf` |
| 2026 | Guía del Proyecto Técnico de RFI | `convocatorias/2026/RestHidrologicoFtal/ProyTecRestFtalIntegral2026.pdf` |
| 2026 | PEG: convocatoria, ROP y Solicitud Única | carpeta `Guardabosques/` (`ConvocaProgramaEstatalGuardabosques202603.pdf`, `ReglasOperacionGuardabosques202603.pdf`, `SolUnicaGuardabosques202603.docx`) — **verificar la ruta completa** |
| 2026 | Listados de resultados por programa y asignación, Listado de Incumplidos (26-oct-2026) | `convocatorias/2026/…` (nombres `ListPersBenef…`, `ListSolNoFact…`, `ListEspera…`, `ListBeneficIncumplidos20261026.pdf`) |
| 2016-2025 | Convocatorias, ROP, formatos y listados por año y programa | `convocatorias/<año>/…` y página Histórico (2016-2018) |

El sitio no publica FO-PB-520-B, FO-PB-509-A ni el formato de reporte mensual, ni fechas de apertura y cierre ni
cifras consolidadas. Algunas rutas se reportaron abreviadas y se deben verificar con el script del Paso 05 antes de
cargarlas. Contacto general publicado: Rancho Guadalupe S/N, Conjunto SEDAGRO, Metepec; las direcciones y teléfonos de
las nueve Delegaciones están en las ROP 2026 (líneas 646-758).
