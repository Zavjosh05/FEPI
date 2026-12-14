"""Ejecuta tandas verificables con los mismos entornos de las dos baterías."""
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from .seleccion import PRODUCTOS

PUENTE = Path(__file__).with_name("lote.py")


@dataclass
class Tanda:
    nombre: str
    directorio: Path
    comando: list
    casos: int = 0
    entrada: bytes | None = None
    version: str = ""

    def descripcion(self):
        if self.entrada is None:
            return subprocess.list2cmdline(self.comando)
        # El puente de comprobación se inyecta por stdin. Mostrar el pytest equivalente, copiable.
        pos = self.comando.index("-")
        args = [a for a in self.comando[pos + 2:] if not a.startswith("--output=")]
        return subprocess.list2cmdline([*self.comando[:pos], "-m", "pytest", *args])

    def ejecutar(self):
        print(f"\n{self.nombre} ({self.casos} casos)" if self.casos else f"\n{self.nombre}", flush=True)
        print(self.descripcion(), flush=True)
        subprocess.run(self.comando, cwd=self.directorio, input=self.entrada, check=True, env=entorno())


def entorno():
    return {**os.environ, "CAPTURAS": "0", "PYTEST_ADDOPTS": "", "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8"}


def docker(maquina):
    prefijo = ["wsl", "--exec"] if os.name == "nt" else []
    # El proyecto separado impide que al detener la demostración se caiga la base de una tanda.
    return prefijo + ["docker", "compose", "-p", f"fepi_impacto_{maquina}", "--profile", "pruebas",
                      "run", "--rm", "-T",
                      "-e", f"BD_NOMBRE=probosque_impacto_{maquina}", "-e", "CAPTURAS=0",
                      "-e", "PYTHONDONTWRITEBYTECODE=1", "pruebas"]


def interprete(raiz):
    for exe in ("Scripts/python.exe", "bin/python") if os.name == "nt" else ("bin/python",):
        ruta = raiz / ".venv" / exe
        if ruta.is_file():
            return str(ruta)
    return sys.executable


def recopilar(cwd, cmd, puente):
    r = subprocess.run(cmd, cwd=cwd, input=puente, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=entorno())
    texto = r.stdout.decode("utf-8", errors="replace")
    for linea in reversed(texto.splitlines()):
        if not r.returncode and linea.startswith("FEPI_CASOS="):
            return json.loads(linea.split("=", 1)[1])
    if r.returncode == 5:
        return [], ""
    print(texto, file=sys.stderr)
    raise RuntimeError("La recopilación de pytest no terminó correctamente.")


def agrupar(p, casos):
    grupos = defaultdict(list)
    vistos = set()
    for nodeid, navegador in casos:
        if nodeid in vistos:
            raise RuntimeError(f"Identificador de pytest repetido en {p}. Revisar la colección.")
        vistos.add(nodeid)
        grupo = "Calculadora" if p == "calculadora" else ("Navegador" if navegador else "Rápidas")
        grupos[grupo].append(nodeid)
    return grupos


def tandas(raiz, plan, maquina, salida):
    resultado = []
    puente = PUENTE.read_bytes()
    if plan.herramienta:
        resultado.append(Tanda("Selector", raiz, [sys.executable, "-B", "-m", "unittest", "discover",
                                                  "-s", "herramientas/impacto", "-t", "herramientas"]))
    for p in PRODUCTOS:
        prefijo = "sistema/" if p == "sistema" else ""
        cwd = raiz / prefijo
        seleccion = sorted(a.removeprefix(prefijo) for a in plan.archivos if a.startswith(p + "/"))
        if not seleccion and p not in plan.completas:
            continue
        es_sistema = p == "sistema"
        if es_sistema:
            base = docker(maquina) + ["python", "-"]
        else:
            base = [interprete(raiz), "-B", "-"]
        opciones = ["-q", "-p", "no:cacheprovider", "--tb=short", "-ra",
                    "--output=/tmp/fepi-impacto" if es_sistema else f"--output={salida}"]
        print(f"Recopilando {p}...", flush=True)
        carpeta = "pruebas" if es_sistema else "calculadora/pruebas"
        while True:
            archivos = [carpeta] if p in plan.completas else seleccion
            casos, version = recopilar(cwd, base + ["inventario", "--collect-only", *opciones, *archivos], puente)
            faltantes = set(seleccion) - {n.split("::")[0] for n, _ in casos}
            if casos and not faltantes:
                break
            if p in plan.completas:
                raise RuntimeError(f"Faltan casos en la colección de {p}. Revisar {sorted(faltantes)}")
            plan.completa(p, "no se recopilaron todas las pruebas esperadas")
            seleccion = sorted(a.removeprefix(prefijo) for a in plan.indice.pruebas[p])
            print(f"Ampliando a {p} completo por una selección incompleta.")
        if es_sistema and p in plan.completas:
            resultado.append(Tanda("Migraciones", cwd, docker(maquina) + ["python", "docker/revisar_migraciones.py"]))
        grupos = agrupar(p, casos)
        for nombre in ("Rápidas", "Navegador", "Calculadora"):
            ids = grupos.get(nombre)
            if not ids:
                continue
            # Solo pasar los archivos de la tanda. La marca resuelve los archivos mixtos.
            archivos = sorted({i.split("::")[0] for i in ids})
            args = []
            if es_sistema:
                navegador = nombre == "Navegador"
                args = ["-m", "navegador" if navegador else "not navegador"]
                n = min(4 if navegador else 10, len(ids))
                if not navegador:
                    n = min(10, 1 + len(ids) // 20)
                args.extend(["-n", str(n), "--maxschedchunk", "2"] if n > 1 else ["-p", "no:xdist"])
            firma = hashlib.sha256(json.dumps(sorted(ids)).encode()).hexdigest()
            resultado.append(Tanda(nombre, cwd, base + [firma, *opciones, *args, *archivos], len(ids), puente, version))
    return resultado
