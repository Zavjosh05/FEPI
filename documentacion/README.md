# Documentación del proyecto

Cada documento se busca por la pregunta que responde. Los PDF se generan con los scripts de
[`../herramientas/`](../herramientas/) a partir de los archivos de texto que están junto a ellos; no se editan a mano.

## 1_proyecto: lo que pidió el cliente y la propuesta

| Documento | Para qué |
| --- | --- |
| [`propuesta/Propuesta_solucion_modular_PROBOSQUE_2026.pdf`](1_proyecto/propuesta/Propuesta_solucion_modular_PROBOSQUE_2026.pdf) | La propuesta de solución: módulos M1–M7, historias, arquitectura y sprints. |
| [`propuesta/Matriz_funciones_historias_PROBOSQUE.xlsx`](1_proyecto/propuesta/Matriz_funciones_historias_PROBOSQUE.xlsx) | Matriz de funciones e historias de usuario. |
| [`propuesta/CONTEXTO.md`](1_proyecto/propuesta/CONTEXTO.md) | Contexto de la propuesta en texto. |
| [`propuesta/original/`](1_proyecto/propuesta/original/LEEME.md) | La propuesta tal como se entregó el 12–13 de noviembre de 2026 (no se toca). |
| [`necesidades/`](1_proyecto/necesidades/Tablas_de_necesidades_por_rol_PROBOSQUE_2026_v12.pdf) | Tablas de necesidades por rol, v12 (y las versiones anteriores en `historico/`). |
| [`historias/CAMBIOS_HU.md`](1_proyecto/historias/CAMBIOS_HU.md) | Registro de cambios de las historias de usuario. |
| `reglas_de_operacion/` | Documentos del cliente sobre las Reglas de Operación (por ejemplo, el manual de formatos). |

Las fuentes que usa el sistema están en una sola copia dentro de `sistema/`, porque la imagen de Docker solo incluye esa
carpeta: las historias de usuario en [`sistema/especificacion/modelo.json`](../sistema/especificacion/modelo.json), las
necesidades en `necesidades_v12.json` y el texto de las Reglas de Operación 2026 en
[`ROP_PROBOSQUE_2026_texto.txt`](../sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt). Las reglas de cada programa,
extraídas de ese texto, están en [`sistema/reglas/`](../sistema/reglas/).

## 2_diseno: cómo está hecho

| Documento | Para qué |
| --- | --- |
| [`arquitectura.svg`](2_diseno/arquitectura.svg) | Arquitectura del sistema. |
| [`persistencia/Diseno_capa_de_persistencia.pdf`](2_diseno/persistencia/Diseno_capa_de_persistencia.pdf) | Base de datos completa: decisiones, diagramas entidad-relación por área, diccionario de datos de las 65 tablas e historial. |
| [`persistencia/Modelo_relacional.html`](2_diseno/persistencia/Modelo_relacional.html) | Modelo relacional interactivo de toda la base (abrir en el navegador): las tablas con sus columnas dentro de su área, cada llave foránea de columna a columna, búsqueda de tablas, panel con lo que apunta a cada tabla y lo que la referencia, y las relaciones de autoría y acuses ocultables. |
| [`persistencia/Analisis_normalizacion_y_propuesta_bd.pdf`](2_diseno/persistencia/Analisis_normalizacion_y_propuesta_bd.pdf) | Estudio de normalización 3FN y consolidación del esquema (78 → 65 tablas, D-50). |
| [`historias_e_interfaces/Historias_de_usuario_e_interfaces.pdf`](2_diseno/historias_e_interfaces/Historias_de_usuario_e_interfaces.pdf) | Cada historia de usuario con sus pantallas. |
| [`../sistema/README.md`](../sistema/README.md) | Detalle técnico del sistema: módulos, decisiones por historia, cómo probar. |
| [`../sistema/docs/modelo_datos.md`](../sistema/docs/modelo_datos.md) | Diagrama entidad-relación generado desde el código. |

## 3_sprints: qué se hizo en cada sprint

Una carpeta por sprint, con todo lo suyo:

| Subcarpeta | Qué hay |
| --- | --- |
| `planeacion/` | Planeación y tareas por persona (sprints 1 y 2). |
| `Resumen_sprint_N.pdf` | Resumen del sprint (se genera de `resumen_contenido.html` y `resumen_datos.json`, con `diagramas/` y `capturas/`). |
| `capturas/` | Capturas de pantalla que toman las pruebas de navegador. |
| `datos_prueba/` | Polígonos, documentos y la secuencia de prueba para revisar el sprint a mano (sprints 1 y 2). |
| `video/` | Índice del video del sprint y los scripts para grabarlo (el MP4 no se versiona). |

[Sprint 1](3_sprints/sprint_1/Resumen_sprint_1.pdf) · [Sprint 2](3_sprints/sprint_2/Resumen_sprint_2.pdf) ·
[Sprint 3](3_sprints/sprint_3/Resumen_sprint_3.pdf)

## 4_usuarios: cómo se instala y se usa

- [Guía de inicio](4_usuarios/GUIA_DE_INICIO.md): instalar Docker en WSL, levantar el sistema, usuarios de demostración y
  qué hacer si algo falla.
- [Manual de usuario](4_usuarios/MANUAL_DE_USUARIO.md): qué hace cada unidad y cada botón.

## 5_seguimiento: qué se decidió y cuándo

| Documento | Para qué |
| --- | --- |
| [`BITACORA.md`](5_seguimiento/BITACORA.md) | Cada propuesta y decisión con su porqué y su estado (IDs D-, P-, R-, W-…). |
| [Notas de revisión](5_seguimiento/NOTAS_REVISION.md) | Alcance del proyecto y evaluación del diseño del sistema. |
| [`AVANCE.md`](5_seguimiento/AVANCE.md) | Tablero de avance por sprint y siguiente paso. |
| [`Registro_de_cambios_observaciones_23_nov.pdf`](5_seguimiento/Registro_de_cambios_observaciones_23_nov.pdf) | Cambios por las observaciones del profesor del 23-nov. |
| [`Registro_de_cambios_historias_e_interfaces.pdf`](5_seguimiento/Registro_de_cambios_historias_e_interfaces.pdf) | Cambios a las historias e interfaces (19-nov). |

## Cómo se regeneran los PDF

Desde la raíz del repositorio, con la imagen de pruebas del sistema:

| PDF | Comando (dentro de `wsl -e bash -lc "…"` en Windows) |
| --- | --- |
| Resumen de un sprint | `docker run --rm -v $PWD:/repo -w /repo --entrypoint python probosque-sistema-pruebas:0.1 herramientas/generar_resumen.py N` |
| Un Markdown (guía, manual, planeación) | `docker run --rm -v $PWD:/repo -w /repo --entrypoint sh probosque-sistema-pruebas:0.1 -c 'pip install -q markdown; python herramientas/md_a_pdf.py ARCHIVO.md'` |
| Historias e interfaces | `docker run --rm -v $PWD:/repo -w /repo --entrypoint python probosque-sistema-pruebas:0.1 herramientas/generar_historias_interfaces.py` |
| Diseño de persistencia | ver `herramientas/persistencia/generar_diseno_persistencia.py` (se corre desde `sistema/`) |
| Modelo relacional | `python herramientas/persistencia/generar_modelo_relacional.py --elk <carpeta>/node_modules/elkjs` desde la raíz, después de `extraer_persistencia.py` (necesita Node y `npm install elkjs@0.9.3 --prefix <carpeta>`, fuera del repositorio) |
| Propuesta | ver `herramientas/propuesta/actualizar_propuesta.py` |
