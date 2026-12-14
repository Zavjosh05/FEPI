"""Ejecuta las pruebas afectadas por cambios de Git. Uso desde la raíz con Python 3.11 o posterior."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from impacto.cambios import cambios, huella, ruta_explicita, solo_casos
from impacto.ejecucion import tandas
from impacto.seleccion import Indice, seleccionar

RAIZ = Path(__file__).resolve().parents[1]


def opciones(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    alcance = parser.add_mutually_exclusive_group()
    alcance.add_argument("--base", help="Commit de partida de la tarea. Por omisión HEAD y los cambios locales.")
    alcance.add_argument("--rutas", nargs="+", help="Ciclo acotado a estos archivos, relativos a la raíz.")
    alcance.add_argument("--completa", action="store_true", help="Ambas baterías, migraciones y selector.")
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--explicar", action="store_true", help="Recopilar y mostrar las tandas sin ejecutarlas.")
    modo.add_argument("--solo-rutas", action="store_true", help="Mostrar el mapa sin arrancar Docker ni pytest.")
    modo.add_argument("--ejecutar", action="store_true", help="Ejecutar la selección (comportamiento predeterminado).")
    parser.add_argument("--maquina", choices=("1", "2", "3"), default=os.environ.get("FEPI_MAQUINA", "1"),
                        help="Aísla la base temporal y el avance. Por omisión FEPI_MAQUINA o 1.")
    parser.add_argument("--reanudar", action="store_true", help="Reutilizar solo tandas completas del mismo corte.")
    args = parser.parse_args(argv)
    if args.maquina not in ("1", "2", "3"):
        parser.error("FEPI_MAQUINA debe ser 1, 2 o 3.")
    if args.reanudar and (args.solo_rutas or args.explicar):
        parser.error("--reanudar requiere una ejecución.")
    return args


def mostrar(plan):
    for nota in plan.notas:
        print(nota)
    for p, motivo in plan.completas.items():
        print(f"Batería completa de {p}. Motivo: {motivo}")
    for archivo, motivo in sorted(plan.archivos.items()):
        if archivo.split("/")[0] not in plan.completas:
            print(f"  {archivo}  ←  {motivo}")
    for p, pruebas in plan.indice.pruebas.items():
        print(f"{p}: {len(pruebas.keys() & plan.archivos.keys())}/{len(pruebas)} archivos de pruebas.")


def escribir(archivo, datos):
    archivo.parent.mkdir(parents=True, exist_ok=True)
    temporal = archivo.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(archivo)


def ejecutar(lotes, archivo, estado, reanudar, comprobar):
    if reanudar and archivo.is_file():
        previo = json.loads(archivo.read_text(encoding="utf-8"))
        if previo["huella"] == estado["huella"]:
            estado["aprobadas"] = previo["aprobadas"]
        else:
            print("Cambió el corte, el entorno o la selección. Se repetirán las tandas.")
    for tarea in lotes:
        if tarea.nombre in estado["aprobadas"]:
            print(f"Reutilizando {tarea.nombre}.")
            continue
        estado["en_curso"] = tarea.nombre
        escribir(archivo, estado)
        inicio = time.monotonic()
        tarea.ejecutar()
        comprobar()
        estado["aprobadas"][tarea.nombre] = round(time.monotonic() - inicio, 2)
        estado["en_curso"] = None
        escribir(archivo, estado)
    comprobar()


def main(argv=None):
    args = opciones(argv)
    base = args.base or "HEAD"
    git = cambios(RAIZ, base)
    rutas = git.rutas
    locales = set()
    if args.rutas:
        rutas = {ruta_explicita(RAIZ, r) for r in args.rutas}
        print("Ciclo limitado a rutas explícitas. Para cerrar, revisar todos los cambios con --base.")
    elif not args.completa:
        locales = {r for r in rutas if solo_casos(RAIZ, git.base, r)}
    print(f"Máquina {args.maquina} · base {git.base[:10]} · HEAD {git.head[:10]}")
    if not rutas and not args.completa:
        print("Sin cambios locales. Para incluir commits ya hechos indicar --base <commit-de-partida>.")
        return
    if not args.completa:
        print("Rutas de partida:", *sorted(rutas), sep="\n  ")
    eliminados = {r for r in rutas if not (RAIZ / r).exists()}
    inicio = huella(RAIZ, git, ())
    plan = seleccionar(Indice.leer(RAIZ), rutas, args.completa, locales, eliminados)
    mostrar(plan)
    if args.solo_rutas:
        return
    if not plan.archivos and not plan.completas:
        print("Solo documentación. No se requiere ejecutar pytest.")
        return
    with tempfile.TemporaryDirectory(prefix="fepi-impacto-") as salida:
        lotes = tandas(RAIZ, plan, args.maquina, salida)
        print("Selección:", ", ".join(f"{t.nombre} ({t.casos})" if t.casos else t.nombre for t in lotes))
        if args.explicar:
            for t in lotes:
                print(t.nombre, f"(desde {t.directorio.relative_to(RAIZ)})", t.descripcion())
            return
        archivo = RAIZ / "sistema/.pytest_cache/impacto" / f"maquina-{args.maquina}.json"
        # El directorio temporal de Playwright cambia en cada ejecución. No identifica un cambio de pruebas.
        comandos = [[a.replace(salida, "<temporal>") for a in t.comando] for t in lotes]
        clave = (args.maquina, sorted(rutas), comandos, [t.version for t in lotes], sys.version, sys.platform)
        if inicio != huella(RAIZ, cambios(RAIZ, base), ()):
            raise RuntimeError("El árbol cambió durante la recopilación. Volver a ejecutar el selector.")
        firma = huella(RAIZ, git, clave)

        def comprobar():
            if huella(RAIZ, cambios(RAIZ, base), clave) != firma:
                raise RuntimeError("El árbol cambió durante las pruebas. Recalcular la selección antes de cerrar.")

        estado = {"base": git.base, "head": git.head, "huella": firma, "maquina": args.maquina,
                  "tandas": [{"grupo": t.nombre, "casos": t.casos, "comando": c} for t, c in zip(lotes, comandos)],
                  "aprobadas": {}}
        ejecutar(lotes, archivo, estado, args.reanudar, comprobar)
        print(f"Selección aprobada. Avance local en {archivo.relative_to(RAIZ)}.")


if __name__ == "__main__":
    if os.name == "nt":
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Interrumpido. Repetir el comando con --reanudar.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Falló {error.cmd[0]} con código {error.returncode}. No se certifica la selección.")
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"No se completó la selección. {error}")
