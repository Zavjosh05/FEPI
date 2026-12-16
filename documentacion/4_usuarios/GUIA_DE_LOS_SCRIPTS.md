# Guía de los scripts de prueba (por programa)

Para probar el sistema inyectando **únicamente los datos del programa que te toca** (`CC`, `MFS`, `PS`, `RHF`, `PSA` o `PEG`), mientras tramitas **una** solicitud a mano y los scripts avanzan las demás de ese mismo programa.

| Script | Para qué | Cuándo se usa |
| --- | --- | --- |
| `escenario_prueba cargar --programa CLAVE` | Inyecta las solicitudes ficticias **solo del programa indicado** (una por perfil y tipo de persona) | Antes de registrar tu solicitud manual de ese programa |
| `escenario_prueba estado --programa CLAVE` | Dice en qué va cada solicitud del escenario en ese programa | Siempre que quieras. No cambia nada |
| `escenario_prueba avanzar --hasta ETAPA --programa CLAVE` | Lleva las solicitudes del escenario de ese programa hasta la etapa que pidas | Cuando la tuya ya llegó a esa etapa |
| `inyectar_registros.py` (`PROGRAMAS="CLAVE:N"`) | Registra de 1 a 3 solicitudes **extra** del programa indicado | Solo si necesitas más expedientes de ese programa |

Los comandos se escriben en **PowerShell**, dentro de la carpeta `sistema`. En Ubuntu son iguales, sin la palabra `wsl`.
Todos los usuarios de prueba usan la contraseña `Probosque2026`.

### Con doble clic: `sistema/scripts_prueba/`

Con el sistema levantado (`docker compose up --build`), cada etapa tiene su `.bat`. Al abrirlo pregunta el programa
(`CC`, `PS`…, varios separados con espacio, o Enter para todos) y al final muestra dónde va cada solicitud.

| Archivo | Qué hace |
| --- | --- |
| `00_estado.bat` | Dónde va cada solicitud del escenario. No cambia nada |
| `01_cargar.bat` | **Diez casos por programa desde el registro** («Solicitud recibida», con acuse): otras personas, núcleos agrarios, Delegaciones y opciones marcadas o sin marcar. Del 1 al 7 cumplen y llegan al cierre; el 8 queda en lista de espera en el Comité; el 9 no es apto en el dictamen técnico y el 10 en el jurídico. Disponibles para los seis programas |
| `02_visita.bat` | (En las carpetas por programa, `02_visita_poligono.bat`.) Visita de campo: técnico asignado, polígono levantado y constancia (PEG no lleva visita) |
| `03_validacion.bat` | Envío a la Dirección y validación; un caso de cada programa recibe el aviso de faltantes y su notificación |
| `04_dictamen.bat` | Dictamen técnico y jurídico, con todos los criterios respondidos (también los de priorización, de los que sale el puntaje del Comité); el caso con faltante entrega otra copia, se valida y alcanza a los demás, aunque no se haya corrido antes `03_validacion.bat` |
| `05_comite.bat` … `12_cierre.bat` | Comité, publicar, notificar, contrato, firma, vale de planta, primer pago y cierre según el programa. En PEG sigue los pasos de la sección 3.6. Para paradas más finas (vale sin surtir, pago sin acuse, cheque remitido) usa las carpetas por programa de la sección 7 |
| `13_agregar.bat` | Más solicitudes cuando se quiera, también después del Comité: entran a la siguiente sesión. Pregunta cuántas y hasta dónde llegan (factible, no factible técnica o jurídica, validada o con faltantes) |
| `01b_cargar_dictaminadas.bat` | El escenario de siempre: una solicitud por perfil ya dictaminada (o rechazada, validada, con faltantes o desechada) más 2 adicionales factibles por programa. Puede convivir con los diez casos |
| `guardar_punto.bat` / `regresar_punto.bat` | Guarda la base y los archivos subidos para volver a ese punto. Regresar pide escribir `SI` y borra lo hecho después |

**Los diez casos suben juntos.** Cada `.bat` lleva los diez casos de cada programa a la etapa siguiente al mismo tiempo, y entre
uno y otro se revisa en pantalla lo que dice la guía de llenado del programa (`datos_prueba_programas/<CLAVE>/GUIA_DE_LLENADO_<CLAVE>.pdf`,
sección «Diez casos desde el registro»): quién solicita, qué se marcó y qué no, y en qué estado debe quedar cada caso después de
cada `.bat`. La misma sección trae la captura de cada caso para registrarlo a mano. Las tres primeras etapas (visita, validación y
dictamen) solo mueven estos diez casos; las del escenario de siempre ya vienen dictaminadas.

- **Se adaptan a lo que se haga a mano.** Cada paso mira el estado del expediente y sigue desde ahí: un oficio ya emitido, un
  pago devuelto por Finanzas, un vale entregado sin surtir, un cheque a medias, una evaluación de reportes sin validar o una
  sesión del Comité abierta en pantalla. Lo que se rechazó, quedó en lista de espera o se dio de baja no se mueve.
- **Las reglas siguen mandando.** Si un expediente no puede avanzar, el script dice cuál y por qué en «No avanzaron» y sigue
  con los demás. Volver a correr el mismo `.bat` lo retoma.
- **Todos los programas a la vez.** Las etapas corren un proceso por programa al mismo tiempo (los seis, de Comité a firma,
  en menos de dos minutos). La carga va en un solo proceso porque los folios de los acuses son un mismo contador.
- Si sale «no puede ser anterior…», es el reloj de WSL que se atrasó unos segundos: vuelva a correr el mismo `.bat`.
- Desde PowerShell se puede hacer lo mismo sin preguntas: `wsl -e bash scripts_prueba/correr.sh "avanzar --hasta comite" CC PS` (los diez casos: `wsl -e bash scripts_prueba/correr.sh "cargar --inicio" PS PEG`).

---

## 1. Preparar la computadora (una sola vez)

**Paso 1.** Desde la carpeta del repositorio, descarga la rama y entra a `sistema`:

```powershell
git checkout mejoras-interfaz-procesos
git pull
cd sistema
```

**Paso 2.** En la carpeta `sistema`, crea un archivo `.env` con esta línea (si ya existe `.env`, reemplaza `DEMO_ESCENARIO` o agrégala):

```env
DEMO_ESCENARIO=por_programa
```

Con `DEMO_ESCENARIO=por_programa` el sistema deja listos los usuarios, catálogos, convocatorias, especies de vivero y modelos de contrato, pero **arranca con 0 solicitudes de 2026** para que solo inyectes el programa que vayas a probar. *(Si en algún momento quieres cargar los seis programas de golpe al arrancar, usa `DEMO_ESCENARIO=corto`.)*

**Paso 3.** Empieza con la base limpia. **Esto borra las solicitudes y los archivos que haya en el sistema de esa computadora.** Escribe los comandos uno por uno:

```powershell
wsl docker compose down -v
wsl docker compose up --build
```

**Paso 4.** Deja abierta esa ventana: si la cierras, el sistema se apaga. Para los demás comandos abre otra ventana de PowerShell en `sistema`.

**Paso 5.** Entra a http://localhost:8080/entrar/. Si sale error 502, espera unos segundos mientras termina de arrancar. La bandeja empezará limpia, sin solicitudes de 2026.

Los días siguientes basta con `wsl docker compose up`. Tus datos se conservan.

---

## 2. Cómo recorrer tu programa

1. **Inyecta solo los datos de tu programa** con el comando `cargar --programa CLAVE` de su bloque en la sección 3. Hazlo **antes** de capturar tu solicitud manual de ese programa.
2. **Registra una solicitud a mano** con los datos, archivos y usuario de `datos_prueba_programas/<CLAVE>/GUIA_DE_LLENADO_<CLAVE>.pdf`, y llévala a mano por visita (salvo PEG), validación y dictámenes hasta que diga **«Dictaminada»**.
3. **Haz la sesión del Comité.** Lo recomendable es hacerla en pantalla con `comite`: crea la sesión, revisa los listados y registra el acta (verás tu solicitud junto con las del escenario de ese programa). Si solo quieres probar lo que sigue, usa el comando `--hasta comite` de tu programa.
4. **Sigue con la tuya a mano.** Al terminar cada etapa, pon al día las demás solicitudes de tu programa con el comando `avanzar` correspondiente. Tu solicitud no aparece en `escenario_prueba estado`; búscala por su folio en la bandeja y, si no sale, elige **«Todos los míos»**: la vista inicial solo muestra lo que le toca a ese usuario.

---

## 3. Comandos por programa (elige solo el tuyo)

### 3.1 Capturando Carbono (`CC`)

- **Guía y archivos:** `datos_prueba_programas/CC/` (o `datos_prueba_programas/CC_PERSONA_MORAL/`).
- **Usuarios principales:** ventanilla `del_amecameca` · técnico `tec_amecameca` · Dirección `dir_drff` · Jurídica `juridica` · Comité `comite` · Finanzas `finanzas` · verificador `ver_amecameca`. No usa Vale de Planta.

#### 1. Inyectar solo las solicitudes de `CC`

Crea 8 solicitudes (5 en «Dictaminada» —3 factibles y 2 no factibles—, 1 «Validada», 1 «Con documentación faltante» y 1 «Desechada»):

```powershell
wsl docker compose exec web python manage.py escenario_prueba cargar --programa CC
```

#### 2. Ver el estado de `CC`

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado --programa CC
```

#### 3. Avanzar `CC` por etapa (corre solo la etapa a la que ya llegó tu solicitud)

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa CC
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta publicada --programa CC
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta notificada --programa CC
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta contrato --programa CC
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa CC
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta pagada --programa CC
```

#### 4. Inyectar solicitudes extra solo de `CC` (opcional, de 1 a 3)

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="CC:2" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

---

### 3.2 Manejo Forestal Sustentable (`MFS`)

- **Guía y archivos:** `datos_prueba_programas/MFS/`.
- **Usuarios principales:** ventanilla `del_amecameca` · técnico `tec_amecameca` · Dirección `dir_drff` · Jurídica `juridica` · Comité `comite` · Finanzas `finanzas`. En estudios técnicos interviene prestador con RFN; no lleva Vale de Planta ni verificador de campo.

#### 1. Inyectar solo las solicitudes de `MFS`

Crea 6 solicitudes (5 en «Dictaminada» —3 factibles y 2 no factibles— y 1 «Con documentación faltante»):

```powershell
wsl docker compose exec web python manage.py escenario_prueba cargar --programa MFS
```

#### 2. Ver el estado de `MFS`

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado --programa MFS
```

#### 3. Avanzar `MFS` por etapa (corre solo la etapa a la que ya llegó tu solicitud)

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa MFS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta publicada --programa MFS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta notificada --programa MFS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta contrato --programa MFS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa MFS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta pagada --programa MFS
```

#### 4. Inyectar solicitudes extra solo de `MFS` (opcional, de 1 a 3)

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="MFS:2" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

---

### 3.3 Plantaciones Sustentables (`PS`)

- **Guía y archivos:** `datos_prueba_programas/PS/`.
- **Usuarios principales:** ventanilla `del_amecameca` · técnico `tec_amecameca` · Dirección `dir_drff` · Jurídica `juridica` · Comité `comite` · Vivero `vivero` · Finanzas `finanzas` · verificador `ver_amecameca`. **Incluye la etapa `planta`** (emisión y surtido del Vale de Planta).

#### 1. Inyectar solo las solicitudes de `PS`

Crea 6 solicitudes (5 en «Dictaminada» —3 factibles y 2 no factibles— y 1 «Con documentación faltante»):

```powershell
wsl docker compose exec web python manage.py escenario_prueba cargar --programa PS
```

#### 2. Ver el estado de `PS`

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado --programa PS
```

#### 3. Avanzar `PS` por etapa (corre solo la etapa a la que ya llegó tu solicitud)

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta publicada --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta notificada --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta contrato --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta planta --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta pagada --programa PS
```

#### 4. Inyectar solicitudes extra solo de `PS` (opcional, de 1 a 3)

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="PS:2" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

---

### 3.4 Restauración Hidrológico-Forestal (`RHF`)

- **Guía y archivos:** `datos_prueba_programas/RHF/`.
- **Usuarios principales:** ventanilla `del_amecameca` · técnico `tec_amecameca` · Dirección `dir_drff` · Jurídica `juridica` · Comité `comite` · Vivero `vivero` · Finanzas `finanzas` · verificador `ver_amecameca`. **Incluye la etapa `planta`** en las modalidades que entregan planta.

#### 1. Inyectar solo las solicitudes de `RHF`

Crea 6 solicitudes (5 en «Dictaminada» —3 factibles y 2 no factibles— y 1 «Validada»):

```powershell
wsl docker compose exec web python manage.py escenario_prueba cargar --programa RHF
```

#### 2. Ver el estado de `RHF`

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado --programa RHF
```

#### 3. Avanzar `RHF` por etapa (corre solo la etapa a la que ya llegó tu solicitud)

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa RHF
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta publicada --programa RHF
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta notificada --programa RHF
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta contrato --programa RHF
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa RHF
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta planta --programa RHF
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta pagada --programa RHF
```

#### 4. Inyectar solicitudes extra solo de `RHF` (opcional, de 1 a 3)

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="RHF:2" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

---

### 3.5 Pago por Servicios Ambientales Hidrológicos (`PSA` · PSAHEM)

- **Guía y archivos:** `datos_prueba_programas/PSA/`.
- **Usuarios principales:** ventanilla **`del_valle`** · técnico `tec_valle` · Dirección `dir_drff` · Jurídica `juridica` · Comité `comite` · Finanzas `finanzas` · Fiduciaria **`fiduciaria`** · verificador `ver_valle`. No usa Vale de Planta; `pagada` cubre la instrucción del Comité a la Fiduciaria, la emisión del cheque y su entrega en Delegación.

#### 1. Inyectar solo las solicitudes de `PSA`

Crea 7 solicitudes (5 en «Dictaminada» —3 factibles y 2 no factibles—, 1 «Validada» y 1 «Con documentación faltante»):

```powershell
wsl docker compose exec web python manage.py escenario_prueba cargar --programa PSA
```

#### 2. Ver el estado de `PSA`

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado --programa PSA
```

#### 3. Avanzar `PSA` por etapa (corre solo la etapa a la que ya llegó tu solicitud)

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa PSA
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta publicada --programa PSA
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta notificada --programa PSA
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta contrato --programa PSA
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa PSA
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta pagada --programa PSA
```

#### 4. Inyectar solicitudes extra solo de `PSA` (opcional, de 1 a 3)

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="PSA:2" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

---

### 3.6 Programa Estatal de Guardabosques (`PEG`)

- **Guía y archivos:** `datos_prueba_programas/PEG/`.
- **Usuarios principales:** ventanilla `del_amecameca` · Dirección **`dir_dpf`** · Jurídica `juridica` · Comité `comite` (CASPEG) · Finanzas `finanzas`. **No lleva visita de campo, polígono ni Vale de Planta**; `pagada` registra, evalúa y valida en el CASPEG el primer reporte mensual antes del primer pago. También confirma y verifica la recepción del depósito.

#### 1. Inyectar solo las solicitudes de `PEG`

Crea 5 solicitudes (4 en «Dictaminada» —3 factibles, dos de ellas del mismo núcleo agrario para comprobar que solo una recibe plaza, y 1 no procedente— y 1 «Validada»):

```powershell
wsl docker compose exec web python manage.py escenario_prueba cargar --programa PEG
```

#### 2. Ver el estado de `PEG`

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado --programa PEG
```

#### 3. Avanzar `PEG` por etapa (corre solo la etapa a la que ya llegó tu solicitud)

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta publicada --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta notificada --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta contrato --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta pagada --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta cerrada --programa PEG
```

**Prueba corta.** Lo más sencillo es la carpeta `scripts_prueba/PEG/` (sección 7), que no pregunta el programa:
`01_cargar.bat` y en orden hasta `09_m1_tres_reportes_listos.bat`, que deja los tres reportes de la ministración 1
validados por el CASPEG. Para pagar a mano sigue la guía de llenado; `10a_m1_pagar_para_portal.bat` paga y deja el
acuse pendiente en el portal del Guardabosque, y `10b_m1_acuse_verificado.bat` lo confirma y verifica. Con los `.bat`
de la raíz es lo mismo: `01_cargar.bat PEG` hasta `11_pago.bat PEG`.

**Prueba anual.** En `scripts_prueba/PEG/` corre `11_m2_reportes_y_pago.bat`, `12_m3_…`, `13_m4_…` y
`14_informe_nucleo_y_cierre.bat` (o `12_cierre.bat PEG` de la raíz, o el último comando del bloque). El script
procesa los reportes y los depósitos restantes, registra la evidencia del informe al núcleo y cierra. Repite el
comando para comprobar que conserva los pagos y acuses.

Cada ministración cubre **tres reportes mensuales** (D-170, supuesto configurable en `datos/ejecucion.json`):

| Modo | Ministración 1 | Ministración 2 | Ministración 3 | Ministración 4 | Estado esperado |
| --- | --- | --- | --- | --- | --- |
| Demostración (atemporal, `CARGAR_DEMO=1`) | Enero a marzo | Abril a junio | Julio a septiembre | Octubre a diciembre | Ejercicio cerrado, con cualquier fecha de firma |
| Oficial, firma en enero | Enero a marzo | Abril a junio | Julio a septiembre | Octubre a diciembre | Ejercicio cerrado |
| Oficial, firma en julio | Julio a septiembre | Octubre a diciembre | Sin meses | Sin meses | Pago detenido en la ministración 3, con su motivo, hasta que PROBOSQUE defina el reparto |

**Prueba manual.** En `datos_prueba_programas/PEG/` elige un PDF por mes desde la firma en
`02_reporte_mensual_por_el_portal/` (doce, uno por mes; tres por ministración). Tras cada depósito, el Guardabosque confirma la recepción en su portal.
Puede adjuntar el archivo correspondiente de `complementarios/`, desde `acuse_deposito_ministracion_1_PEG.pdf`
hasta `acuse_deposito_ministracion_4_PEG.pdf`, o generar la constancia. Delegación o Finanzas verifica cada acuse.
Antes del cierre, adjunta `complementarios/evidencia_informe_nucleo_PEG.pdf` en «Enviar otro documento».

#### 4. Inyectar solicitudes extra solo de `PEG` (opcional, de 1 a 3)

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="PEG:2" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

---

## 4. Referencia de etapas

`escenario_prueba avanzar` ejecuta la etapa indicada en `--hasta` **y todas las anteriores que falten** en ese programa:

| Etapa | Qué hace | Quién lo haría a mano | Qué revisar |
| --- | --- | --- | --- |
| `comite` | Sesión con acta | `comite` | Las aprobadas avanzan y las no factibles terminan. Si la sesión la hace el script, una queda en lista de espera |
| `publicada` | Publica los resultados | `dir_drff` (PEG: `dir_dpf`) | Salen en http://localhost:8080/contrato/resultados/, en «Ver listados» de cada programa |
| `notificada` | Avisa a cada persona | Delegación del folio | Queda la notificación en el expediente |
| `contrato` | Elabora el contrato y lo envía | Dirección y `juridica` | La Delegación lo recibe |
| `firmada` | Registra la firma | Delegación del folio | Se crea el acceso al portal, si aplica |
| `planta` | Entrega el vale y la planta | Delegación y `vivero` | Solo aplica en `PS` y `RHF` |
| `pagada` | Hace el primer pago | Dirección y `finanzas` | En `PSA` termina con el cheque entregado |
| `cerrada` | Recibe el aviso de término o el informe, lo verifica, paga la segunda ministración si la hay y cierra el expediente | Delegación, Dirección y `finanzas` | Queda lista para publicar el padrón. En PEG procesa los grupos restantes y el informe al núcleo si la fecha de firma lo permite |

La Delegación del folio se reconoce por sus letras: `AME` es `del_amecameca`, `TOL` es `del_toluca` y `VAL` es `del_valle`.

---

## 5. Lo que hay que saber antes de avanzar

- **Inyecta primero el escenario del programa y después captura la tuya.** Así los folios quedan en orden cronológico y `cargar --programa` no encuentra solicitudes ajenas previas en ese programa.
- **Puedes probar otro programa después sin borrar la base.** Basta con correr `cargar --programa OTRA_CLAVE` para ese nuevo programa: no toca lo que ya hiciste en el primero.
- **No hay botón de regresar.** Para repetir una etapa desde cero hay que volver a la base limpia (sección 1, paso 3); eso borra todas las solicitudes.
- **La sesión y la publicación son de todo el programa.** Si tu solicitud ya está dictaminada, `avanzar` la incluye en el acta. Si quieres hacer tú la sesión en pantalla, hazla **antes** de usar `avanzar`.
- **Desde la notificación, el script solo mueve las suyas.** La tuya la sigues tú.
- **Quien no pasó no avanza.** Las no factibles y las desechadas ya terminaron. La que queda en lista de espera solo entra si el Comité le reasigna recurso en una sesión de seguimiento.
- **Se puede repetir el mismo comando.** Lo que ya está cargado o avanzado se omite sin duplicar, también con `inyectar_registros.py` el mismo día.
- **Opciones extra de `inyectar_registros.py`.** Cambia `:2` por `:1`, `:2` o `:3`. Agrega `-e HASTA=registro` antes de `-v` si quieres dejarlas recién recibidas en ventanilla (sin dictaminar), o `-e SIMULAR=1 -e ARCHIVOS_RAIZ=/tmp/simulacion` para ensayar sin guardar nada.
- **En PS, una solicitud solo recibe planta.** Es de plantaciones navideñas: según las reglas no lleva dinero, así que termina en «Planta entregada».
- **Llega hasta el cierre del expediente.** Con `--hasta cerrada` quedan listas para el padrón, que se publica en pantalla. Prueba los refrendos a mano. En PEG, en demostración cierra con cualquier fecha de firma; fuera de ella revisa la tabla de la sección 3.6.
- **Las fechas límite están abiertas.** Las reglas piden terminar los trabajos el 13 de noviembre (CC), el 30 de septiembre (PS) y el 30 de septiembre o de octubre (RHF). En la base de prueba se mueven al 31 de diciembre para que el aviso de término y el informe no salgan vencidos. Si ves las fechas oficiales, corre `wsl docker compose exec web python manage.py escenario_prueba plazos`.
- **Revisa el calendario de prueba.** En Docker con carga de demostración, `VIGENCIA_PRUEBAS=1` permite seguir registrando en las convocatorias de demostración después del 20 de diciembre y al cambiar de año. Las convocatorias oficiales conservan su cierre. Con la opción apagada, las cinco de demostración con fecha de cierre reciben hasta el 20 de diciembre de 2026. PEG recibe hasta el fin del ejercicio.


---

## 6. Si algo falla

| Qué sale | Qué hacer |
| --- | --- |
| `docker` no se reconoce | Falta `wsl` al principio del comando |
| `no configuration file provided` | No estás en la carpeta `sistema` |
| `service "web" is not running` | El sistema está apagado: `wsl docker compose up` |
| Error 502 en la página | Está arrancando. Espera unos segundos y recarga |
| `No hay solicitudes del escenario cargadas para CLAVE` | Aún no inyectas ese programa: corre `cargar --programa CLAVE` |
| `Primero cargue el escenario…` | Intentaste `avanzar` un programa que aún no has inyectado con `cargar --programa CLAVE` |
| `La base ya tiene solicitudes de 2026 que no son del escenario` | La base tenía la demostración completa, o registraste o inyectaste extras antes del primer `cargar` (entonces falla en todos los programas): revisa `DEMO_ESCENARIO=por_programa` en `.env` y repite el paso 3 de la sección 1 |
| `Nada por avanzar` | Las solicitudes de ese programa ya están en esa etapa (o pediste `planta` en un programa que no usa Vale). No es un error |
| Error que dice el programa y la etapa | Nada de ese programa se guardó. Copia el mensaje completo y compártelo |

Más detalle de la instalación en la [Guía de inicio](GUIA_DE_INICIO.md).


---

## 7. Scripts específicos por programa y modo atemporal (W-79)

En `sistema/scripts_prueba/` existen **6 subcarpetas listas para doble clic sin pedir clave de programa** (`PEG/`, `PS/`, `RHF/`, `PSA/`, `CC/` y `MFS/`), además de los `.bat` generales de la raíz (que se conservan para retrocompatibilidad).

En demostración (`CARGAR_DEMO=1`, `VIGENCIA_PRUEBAS=1` o `PILOTO_SIN_FECHAS=1`), el **modo atemporal** (`modo_atemporal_activo()`) permite recorrer los seis programas en cualquier fecha sin mover el reloj del servidor:
- **PEG** expone los 12 meses del ejercicio en **4 bloques de 3 reportes por ministración** (`D-170`, configurable en `sistema/datos/ejecucion.json`) y no marca `No entregó` automático por fecha pasada.
- **Comité**, **Convocatorias**, **Vales de Planta**, **Cheques PSAHEM** y **faltantes de ventanilla** no bloquean el flujo feliz por caducidad de calendario en demo (en producción `CARGAR_DEMO=0` las reglas oficiales siguen intactas).
- En **PS**, el escenario dictaminado (`cargar --programa PS`) incluye un caso de `mantenimiento_navidenas` (Concepto III sin recurso monetario).

### Carpetas de doble clic por programa

| Carpeta | Scripts principales (en orden) | Paradas útiles para demostrar con el cliente |
| --- | --- | --- |
| `scripts_prueba/PEG/` | `01_cargar.bat` … `08_firma_y_credencial.bat`, `09_m1_tres_reportes_listos.bat`, `10a_m1_pagar_para_portal.bat`, `10b_m1_acuse_verificado.bat`, `11_m2_reportes_y_pago.bat`, `12_m3_reportes_y_pago.bat`, `13_m4_reportes_y_pago.bat`, `14_informe_nucleo_y_cierre.bat` | `09` deja los **3 reportes de M1** validados por CASPEG para pagar M1 a mano; `10a` paga M1 dejando el acuse pendiente en el portal del Guardabosque. |
| `scripts_prueba/PS/` | `01_cargar.bat` … `09_firma.bat`, `10a_vale_emitido.bat`, `10b_planta_surtida.bat`, `11_pago_m1.bat`, `12_aviso_y_verificacion.bat`, `13_pago_m2_y_cierre.bat` | `10a` emite el Vale de Planta sin surtir (listo para vivero); `12` llega hasta verificación antes de M2 y cierre. |
| `scripts_prueba/RHF/` | `01_cargar.bat` … `09_firma.bat`, `10a_vale_emitido.bat`, `10b_planta_surtida.bat`, `11_pago_m1.bat`, `12_aviso_y_verificacion.bat`, `13_pago_m2_y_cierre.bat` | Igual que PS (omite Vale de Planta en Modalidad 1). |
| `scripts_prueba/PSA/` | `01_cargar.bat` … `09_firma.bat`, `10a_m1_remitida_fiduciaria.bat`, `10b_m1_cheque_entregado.bat`, `11_informe_y_verificacion.bat`, `12_m2_cheque_y_cierre.bat` | `10a` deja M1 en `remitida_fiduciaria` para que `fiduciaria` emita y envíe el cheque en pantalla. |
| `scripts_prueba/CC/` | `01_cargar.bat` … `09_firma.bat`, `10_pago_m1.bat`, `11_aviso_informe_y_verificacion.bat`, `12_pago_m2_y_cierre.bat` | `11` carga aviso de término + Informe final `FO-PB-509-A` y registra la verificación en campo. |
| `scripts_prueba/MFS/` | `01_cargar.bat` … `09_firma_y_pstf.bat`, `10_pago_m1.bat`, `11_entregable_y_revision.bat`, `12_pago_m2_y_cierre.bat` | `11` carga bitácora ETF o solicitud de auditoría FSC y completa la revisión documental. |

### Un solo folio de PS (`PS/por_folio.bat`)

`PS/por_folio.bat` mueve **un solo folio de PS** sin tocar los demás, igual que `PEG/por_folio.bat` en Guardabosques. Al abrirlo con doble clic lista los folios, pide el folio y la etapa, y confirma antes de avanzar. Desde PowerShell, en la carpeta `sistema`:

```powershell
.\scripts_prueba\PS\por_folio.bat listar
.\scripts_prueba\PS\por_folio.bat vale PS-2026-AME-0001
.\scripts_prueba\PS\por_folio.bat planta PS-2026-AME-0001 PS-2026-VAL-0003
.\scripts_prueba\PS\por_folio.bat m1 todos
.\scripts_prueba\PS\por_folio.bat estado PS-2026-AME-0001
```

Se puede mover **un folio, un grupo** (varios folios separados con espacio) **o todos** (`todos`) a la misma etapa. Cada folio avanza por su cuenta: si uno no puede, el script dice por qué y sigue con los demás, y los folios que no escribes no cambian. `PEG/por_folio.bat` acepta lo mismo, con el punto de parada al final: `.\scripts_prueba\PEG\por_folio.bat 2 PEG-2026-AME-0001 PEG-2026-TOL-0002 reportes`.

Etapas: `visita`, `validada`, `dictaminada`, `notificada`, `contrato`, `firmada`, `vale` (vale sin surtir), `planta` (vale surtido), `m1` (primera ministración), `aviso` (aviso de término), `verificada`, `m2` (ministraciones restantes sin cerrar) y `cierre`. El Comité y la publicación son de todo el listado: si el folio espera alguno de los dos, el script lo dice y hay que correr `PS/05_comite.bat` o `PS/06_publicar.bat`. Detalle en el `README.md` del sistema.

### Ejemplos de hitos granulares desde PowerShell

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta m1_reportes --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta m1_pagada_sin_acuse --programa PEG
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta vale_emitido --programa PS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta m1_remitida --programa PSA
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comprobacion --programa CC
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta verificada --programa MFS
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta cierre_variado --programa PEG
```

Para poblar **Resultados finales y Análisis del ejercicio** con todos los casos posibles, ejecuta `14_cierre_con_todos_los_casos.bat` (o el script equivalente dentro de cada carpeta de programa). Agrega solicitudes hasta que cada programa tenga, como mínimo:

| Final del ejercicio | Casos | Qué se ve |
| --- | --- | --- |
| Concluido (`ejercicio_cerrado`) | 3 | Cumplieron. En PEG, con 12 reportes y cuatro depósitos verificados |
| Por devolver (`en_devolucion`) | 2 | Incumplieron. Requerimiento emitido y saldo por cobrar |
| Reintegrado (`reintegrada`) | 2 | Incumplieron y devolvieron el recurso. El comprobante está en la carpeta 08 |
| Lista de espera | 2 | Factibles sin recurso en el ejercicio |
| No factible | 2 | Uno por dictamen técnico y otro por jurídico |
| Documentación incompleta (`faltantes`) | 1 | No completó sus documentos |

Además publica el padrón y envía el informe anual. Se puede correr varias veces: solo agrega lo que falte y respeta lo hecho a mano. Las cifras están en `CASOS_CIERRE_VARIADO` de `sistema/nucleo/escenario.py`.
