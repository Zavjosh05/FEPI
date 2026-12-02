# FEPI · Programas de PROBOSQUE 2026

Repositorio de la materia de FEPI: levantamiento de necesidades de los programas 2026 de PROBOSQUE (Protectora de
Bosques del Estado de México), su propuesta de solución y dos prototipos.

| Carpeta | Qué hay |
| --- | --- |
| [`sistema/`](sistema/README.md) | **Sistema de programas**: aplicación web (Django, PostGIS, Docker) que lleva el trámite de los seis programas, de la solicitud al cierre del ejercicio. |
| [`calculadora/`](calculadora/README.md) | **Calculadora forestal**: estima la masa forestal del Estado de México por año, su balance y la pérdida por incendios, con imágenes satelitales. |
| [`docs/`](docs/calculadora/index.html) | La página publicada de la Calculadora (`calculadora/` como sitio y `mapa_edomex.html` en un solo archivo). |
| [`documentacion/`](documentacion/README.md) | Toda la documentación del proyecto, ordenada por pregunta (ver abajo). |
| [`herramientas/`](herramientas/) | Los scripts que generan los documentos en PDF (resúmenes, historias e interfaces, persistencia, propuesta). |

## Por dónde empezar

- **Ponerlo a funcionar:** [Guía de inicio](documentacion/4_usuarios/GUIA_DE_INICIO.md) (Docker en WSL, usuarios de demostración y
  qué hacer si algo falla).
- **Usarlo:** [Manual de usuario](documentacion/4_usuarios/MANUAL_DE_USUARIO.md).
- **Entender el proyecto:** [índice de la documentación](documentacion/README.md).
- **Trabajar en el proyecto** (agentes automáticos o personas): [`AGENTS.md`](AGENTS.md), con las reglas, los comandos y el
  tablero para coordinarse.

## La documentación, por pregunta

| Pregunta | Carpeta |
| --- | --- |
| ¿Qué pidió el cliente y qué se propuso? | [`documentacion/1_proyecto/`](documentacion/README.md#1_proyecto-lo-que-pidió-el-cliente-y-la-propuesta) |
| ¿Cómo está hecho el sistema? | [`documentacion/2_diseno/`](documentacion/README.md#2_diseno-cómo-está-hecho) |
| ¿Qué se hizo en cada sprint? | [`documentacion/3_sprints/`](documentacion/README.md#3_sprints-qué-se-hizo-en-cada-sprint) |
| ¿Cómo lo instalo y lo uso? | [`documentacion/4_usuarios/`](documentacion/README.md#4_usuarios-cómo-se-instala-y-se-usa) |
| ¿Qué se decidió y cuándo? | [`documentacion/5_seguimiento/`](documentacion/README.md#5_seguimiento-qué-se-decidió-y-cuándo) |

## Ramas

Todo el trabajo está en **`main`**. Las ramas `sprint-1` y `sprint-2` conservan el sistema tal como se entregó al
cerrar cada sprint (con su propia organización de carpetas); ya no se trabaja en ellas.

## Licencia

Ver [`LICENSE`](LICENSE).
