# Guía de prueba · Catálogo de programas y convocatorias (CRUD)

**Sistema de programas de PROBOSQUE 2026 · HU-8.3 (Punto 19 del plan de mejoras) · datos ficticios**

Esta guía recorre de principio a fin el alta, la consulta, la edición y la baja de un programa y de su convocatoria,
con los errores que el sistema debe detener. El programa de la prueba, **PRAI · Programa de Restauración de Áreas
Incendiadas**, es ficticio y **no tiene reglas cargadas**. Por eso solo puede publicar una convocatoria informativa:
no abre recepción en la ventanilla.

El mismo caso corre solo en cada batería de pruebas:
`sistema/pruebas/e2e/test_flujo_crud_programas.py`. Los envíos con datos malos que el navegador no deja mandar están en
`sistema/pruebas/test_hu_8_3_robustez.py`.

## Antes de empezar

1. Desde `sistema/` (en Windows, con `wsl` delante): `docker compose down -v` y luego `docker compose up --build`.
2. Abre **http://localhost:8080/entrar/**. Contraseña de demostración de todos los usuarios: **`Probosque2026`** (solo
   pruebas locales).
3. Usuarios: `admin` (administración), `del_amecameca` (ventanilla) y `dir_drff` (Dirección, para comprobar que no
   entra).
4. Las pantallas están en el menú superior **Administración → Programas** (`/administracion/programas/`) y
   **Administración → Convocatorias** (`/administracion/convocatorias/`). Ese menú solo lo ve la administración.

## Datos del caso

| Dato | Valor |
| --- | --- |
| Clave | `PRAI` (primero se prueba `cc`, que ya existe) |
| Nombre | Programa de Restauración de Áreas Incendiadas (luego se le agrega «(piloto)») |
| Descripción | Programa ficticio para probar el catálogo. |
| Usa polígono y visita técnica | No (desmarcar) |
| Nombre histórico | `PRORAI`, años `2019-2023` |
| Convocatoria | «Convocatoria 2026 · PRAI», año 2026, estado «Publicada» |
| Fechas de recepción | Primero apertura 15-dic-2026 y cierre 01-dic-2026 (error); después del 01-dic al 20-dic-2026 |
| Documento oficial | «Reglas de Operación 2026», `https://probosque.edomex.gob.mx/reglas_prai_2026.pdf`, formato `pdf` |
| Pregunta frecuente | «¿Quién puede participar?», contenido `Ejidos con **superficie afectada**. <script>alert(1)</script>` |

## Flujo en 10 tramos

| # | Usuario | Qué hacer | Resultado esperado |
| --- | --- | --- | --- |
| 1 | `del_amecameca`, `dir_drff` | Abrir `/administracion/programas/`. | **403**: solo la administración entra. Su menú tampoco tiene «Administración». |
| 2 | `admin` | «Nuevo programa». Guardar vacío; luego clave `cc` y nombre «Programa repetido». Después capturar el caso PRAI completo y guardar. | Vacío: el navegador pide los campos obligatorios. `cc`: «Ya existe un programa con la clave «CC»» y **lo capturado se conserva**. PRAI: «Programa «PRAI · …» creado», la pantalla dice «Reglas cargadas: No» y el nombre histórico queda guardado. |
| 3 | `admin` | Agregar «(piloto)» al nombre y guardar. Después abrir **CC**, cambiar su clave a `CCX` y guardar. | «Programa «PRAI» actualizado» y el nombre nuevo aparece en el catálogo. El cambio queda guardado en el historial con `admin`, fecha y hora (lo comprueba la prueba automática; la pantalla todavía no lo muestra). En CC: «La clave «CC» no se puede cambiar…», porque CC ya tiene ejercicios, convocatorias y reglas; la clave sigue siendo CC. |
| 4 | `admin` | «Administración → Convocatorias» → «Nueva convocatoria» con los datos del caso, primero con cierre antes de la apertura, luego con las fechas buenas y **«Abrir recepción en el sistema» marcada**, y al final desmarcada. Después intentar otra convocatoria de PRAI 2026. | Fechas al revés: «La fecha de cierre de recepción no puede ser anterior a la de apertura». Con recepción abierta: «…no tiene reglas cargadas… Puede publicar la convocatoria solo como informativa». Sin ella: «Convocatoria «Convocatoria 2026 · PRAI» creada». La segunda: «Ya existe una convocatoria de PRAI para 2026: edítela o duplíquela…». |
| 5 | `admin` | En la convocatoria, agregar el documento oficial y la pregunta frecuente (marcar «Es pregunta frecuente»). | «Documento «Reglas de Operación 2026» agregado» y «Bloque «¿Quién puede participar?» agregado». El campo de URL solo acepta direcciones `http://` o `https://`: el servidor también lo revisa, aunque se salte el navegador. |
| 6 | `admin`, luego sin sesión, luego `del_amecameca` | «Vista previa». Salir y abrir `/convocatorias/` y `/convocatorias/PRAI/`. Entrar como ventanilla y abrir «Registrar solicitud». | La vista previa y la ficha pública muestran la pregunta con el texto en negritas y el `<script>` **como texto**, sin ejecutarse. La lista pública incluye PRAI y la ficha enlaza al PDF oficial. En la ventanilla, PRAI **no** aparece en «Programa y ejercicio», porque no tiene reglas. |
| 7 | `admin` | En la convocatoria 2026, «Duplicar al año siguiente». Volver a la de 2026 y duplicar otra vez. | «Convocatoria duplicada para 2027 en borrador», con su documento y su pregunta copiados. La segunda vez: «Ya existe una convocatoria de PRAI para 2027». |
| 8 | `admin` | Abrir la de 2027 → «Eliminar o archivar». Después abrir la convocatoria **CC 2026**, que tiene solicitudes de la demostración, → «Eliminar o archivar». | La de 2027 se borra («Convocatoria eliminada»). CC 2026 **no se borra**: «…se archivó en lugar de borrarse para conservar el historial». |
| 9 | `admin` y `del_amecameca` | Abrir el programa **CC** → «Eliminar o desactivar». Como ventanilla, abrir «Registrar solicitud». Como `admin`, marcar «Programa activo» en CC y guardar; volver a la ventanilla. Como `admin`, abrir la convocatoria CC 2026, cambiar su estado a «Publicada» y guardar; volver a la ventanilla. Por último, «Eliminar o desactivar» en **PRAI** y abrir `/convocatorias/PRAI/` sin sesión. | CC: «…solo se desactivó», porque tiene historial. Desactivado, **Capturando Carbono desaparece de la ventanilla**. Reactivado, sigue sin aparecer, porque su convocatoria quedó archivada en el paso 8 y una convocatoria archivada no recibe solicitudes (`P-147`); al publicarla de nuevo, vuelve. PRAI se desactiva porque aún tiene su convocatoria, y su ficha pública da **404**. |
| 10 | `admin` | Eliminar la convocatoria 2026 de PRAI; después «Eliminar o desactivar» en PRAI. | Sin convocatorias ni ejercicios, el programa **se elimina**: «Programa «PRAI» eliminado», y ya no aparece en el catálogo. |

**Al terminar:** la convocatoria de CC 2026 quedó publicada otra vez y CC activo. Para volver a la demostración del día, corre de nuevo
`docker compose down -v` y luego `docker compose up --build`.

## Qué revisa el sistema aunque el navegador lo deje pasar

Estos casos no se pueden escribir en la pantalla, porque el navegador los detiene o no hay campo para ellos. Si llegan
al servidor, por ejemplo con una herramienta que arme la petición, se responden con un mensaje y no se guarda nada. Los
prueba `test_hu_8_3_robustez.py`.

| Envío | Mensaje |
| --- | --- |
| Año `-5` o fuera de 2000–2100 | «El año de la convocatoria debe estar entre 2000 y 2100.» |
| Título de más de 250 caracteres; título de bloque de más de 200; formato de documento de más de 20; clave de campo extra de más de 60 | «… no puede exceder N caracteres.» |
| Estado, tipo de documento o tipo de campo extra que no existe | «Estado de convocatoria no válido.» / «Tipo de documento no válido.» / «Tipo de campo no válido.» |
| Fecha mal escrita (`2027-13-45`) | «La fecha de publicación no es válida: escríbala como AAAA-MM-DD.» |
| Orden `abc`, `-1` o `2.5` | «El orden … debe ser un número entero de 0 en adelante.» |
| URL `javascript:…`, `ftp://…` o sin `http(s)://` | «La URL del documento debe ser una dirección web completa que empiece con http:// o https://.» |
| Archivo adjunto que dice ser PDF y no lo es | «… no corresponde a lo solicitado (su contenido no es un PDF) …» |
| Cambiar el año de una convocatoria a uno ocupado | «Ya existe una convocatoria de … para …» |

Antes de esta guía, los envíos de las filas de año, largo, orden y año ocupado, y cualquier error al guardar una
convocatoria existente, daban **HTTP 500** (bitácora `P-64` y `P-65`).

## Lo que esta prueba no cubre

- El **historial de cambios** de un programa o una convocatoria se guarda, pero no hay pantalla para consultarlo:
  ni en «Administración» ni en `/admin/`.
- Los **campos extra** de una convocatoria no tienen todavía formulario en pantalla: solo se crean con el servicio
  `guardar_campo_extra`, que también valida.
- Un programa nuevo **con** reglas necesita su archivo `sistema/reglas/<CLAVE>.json`, extraído de las Reglas de
  Operación. Eso no se hace desde la pantalla.
