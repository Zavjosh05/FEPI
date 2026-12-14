# Guía de los scripts de prueba

Para probar el sistema con **una** solicitud tramitada a mano, mientras los scripts preparan y avanzan las demás.

| Script | Para qué | Cuándo se usa |
| --- | --- | --- |
| `escenario_prueba cargar` | Crea 38 solicitudes ficticias, una por tipo de persona y programa | Corre solo al levantar el sistema con una base limpia |
| `escenario_prueba estado` | Dice en qué va cada solicitud del escenario | Siempre que quieras. No cambia nada |
| `escenario_prueba avanzar` | Lleva las solicitudes del escenario hasta la etapa que pidas | Cuando la tuya ya llegó a esa etapa |
| `inyectar_registros.py` | Registra solicitudes **extra** de CC, PS o PEG | Solo si necesitas más |

Los comandos se escriben en **PowerShell**, dentro de la carpeta `sistema`. En Ubuntu son iguales, sin la palabra `wsl`.
Todos los usuarios de prueba usan la contraseña `Probosque2026`.

## 1. Preparar la computadora (una sola vez)

**Paso 1.** Desde la carpeta del repositorio, descarga la rama y entra a `sistema`:

```powershell
git checkout mejoras-interfaz-procesos
git pull
cd sistema
```

**Paso 2.** En la carpeta `sistema`, crea un archivo que se llame `.env` con esta línea. Si ya existe, solo agrégala:

```
DEMO_ESCENARIO=corto
```

**Paso 3.** Empieza con la base limpia. **Esto borra las solicitudes y los archivos que haya en el sistema de esa
computadora.** Escribe los comandos uno por uno:

```powershell
wsl docker compose down -v
wsl docker compose up --build
```

**Paso 4.** Deja abierta esa ventana: si la cierras, el sistema se apaga. Para los demás comandos abre otra ventana de
PowerShell en `sistema`.

**Paso 5.** Entra a http://localhost:8080/entrar/. Si sale error 502, espera un momento: todavía está cargando.

Los días siguientes basta con `wsl docker compose up`. Tus datos se conservan.

## 2. Ver cómo va todo

```powershell
wsl docker compose exec web python manage.py escenario_prueba estado
```

Al empezar deben salir 38 solicitudes: 29 en «Dictaminada», listas para el Comité, y 9 que se quedaron antes (con
documentos faltantes, sin dictaminar o desechadas). Tu solicitud no sale en esta lista; búscala en la bandeja.

## 3. El recorrido

**Paso 1. Registra una solicitud a mano.** Usa los datos, los archivos y el usuario que dice la guía de llenado del
programa, en `datos_prueba_programas/` (casi siempre `del_amecameca`; en PSAHEM, `del_valle`).

**Paso 2. Llévala a mano** por visita, validación y dictámenes, hasta que diga «Dictaminada». PEG no lleva visita.

**Paso 3. Haz la sesión del Comité.** Lo recomendable es hacerla en pantalla con el usuario `comite`: crea la sesión, revisa
los listados y registra el acta. Verás tu solicitud junto con las del escenario. Si solo quieres probar lo que sigue, deja
que la haga el script:

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta comite --programa CC
```

**Paso 4. Sigue con la tuya a mano.** Al terminar cada etapa, pon las demás al día con el script (sección 4).

Cambia `CC` por el programa que estés probando: `CC`, `MFS`, `PS`, `RHF`, `PSA` (PSAHEM) o `PEG`. Puedes poner varios,
separados por espacios. Sin `--programa` avanzan los seis.

## 4. Las etapas

El script hace la etapa que pides **y todas las anteriores que falten**. La etapa se escribe después de `--hasta`. Van en
este orden:

| Etapa | Qué hace | Quién lo haría a mano | Qué revisar |
| --- | --- | --- | --- |
| `comite` | Sesión con acta | `comite` | Las aprobadas avanzan, una queda en lista de espera y las no factibles terminan |
| `publicada` | Publica los resultados | `dir_drff` (PEG: `dir_dpf`) | Salen en http://localhost:8080/contrato/resultados/ |
| `notificada` | Avisa a cada persona | Delegación del folio | Queda la notificación en el expediente |
| `contrato` | Valida el modelo, elabora el contrato y lo envía | Dirección y `juridica` | La Delegación lo recibe |
| `firmada` | Registra la firma | Delegación del folio | Se crea el acceso al portal, si aplica |
| `planta` | Entrega el vale y la planta | Delegación y `vivero` | Solo cambia donde hay planta |
| `pagada` | Hace el primer pago | Dirección y `finanzas` | En PSAHEM termina con el cheque entregado |

La Delegación del folio se reconoce por sus letras: `AME` es `del_amecameca`, `TOL` es `del_toluca` y `VAL` es `del_valle`.

Ejemplo, para dejar Plantaciones con el contrato firmado:

```powershell
wsl docker compose exec web python manage.py escenario_prueba avanzar --hasta firmada --programa PS
```

## 5. Lo que hay que saber antes de avanzar

- **No hay botón de regresar.** Para repetir una etapa hay que volver a la base limpia (sección 1, paso 3). Se borra también
  tu solicitud.
- **La sesión y la publicación son de todo el programa.** Si tu solicitud ya está dictaminada, el script la incluye en el
  acta. Si quieres hacer tú la sesión, hazla **antes** de usar `avanzar`, con cualquier etapa.
- **Desde la notificación, el script solo mueve las suyas.** La tuya la sigues tú.
- **Quien no pasó no avanza.** Las no factibles y las desechadas ya terminaron. La que está en lista de espera solo entra
  si el Comité le asigna recurso después.
- **Se puede repetir el mismo comando.** Lo que ya está hecho se omite.
- **Termina en el primer pago.** Los reportes, el segundo pago, el cierre y los refrendos se prueban a mano.
- **La ventanilla cierra el 20 de diciembre de 2026** en los programas de demostración, salvo PEG. Para registrar después,
  entra con `admin` a http://localhost:8080/administracion/convocatorias/ y cambia la fecha de cierre.

## 6. Agregar solicitudes extra (opcional)

Con el sistema levantado. Este ejemplo agrega dos de CC y una de PEG, ya dictaminadas:

```powershell
wsl docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -e PROGRAMAS="CC:2 PEG:1" -v ../:/repo:ro web python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"
```

- Acepta CC, PS y PEG, de 1 a 3 de cada uno.
- Para dejarlas recién registradas, agrega `-e HASTA=registro` antes de `-v`.
- Para ensayar sin guardar nada, agrega `-e SIMULAR=1 -e ARCHIVOS_RAIZ=/tmp/simulacion` antes de `-v`.
- `escenario_prueba` las toma en cuenta en la sesión y la publicación. Después se siguen a mano.

## 7. Si algo falla

| Qué sale | Qué hacer |
| --- | --- |
| `docker` no se reconoce | Falta `wsl` al principio del comando |
| `no configuration file provided` | No estás en la carpeta `sistema` |
| `service "web" is not running` | El sistema está apagado: `wsl docker compose up` |
| Error 502 en la página | Está arrancando. Espera unos segundos y recarga |
| `Primero cargue el escenario` | La base tiene otros datos: revisa `.env` y repite el paso 3 de la sección 1 |
| `La base ya tiene solicitudes de 2026 que no son del escenario` | Lo mismo: el escenario solo se carga en una base limpia |
| `Nada por avanzar` | Esas solicitudes ya están en esa etapa. No es un error |
| Error que dice el programa y la etapa | Nada de ese programa se guardó. Copia el mensaje completo y compártelo |

Más detalle de la instalación en la [Guía de inicio](GUIA_DE_INICIO.md).
