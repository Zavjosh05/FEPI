"""Lectura de Git y huella local. Nunca altera el índice ni la copia de trabajo."""
import ast
from dataclasses import dataclass
import hashlib
import os
from pathlib import PurePosixPath
import subprocess


def git(raiz, *args):
    return subprocess.run(["git", *args], cwd=raiz, stdout=subprocess.PIPE, check=True).stdout


def revision(raiz, referencia):
    return git(raiz, "rev-parse", "--verify", "--end-of-options", referencia + "^{commit}").decode().strip()


def _rutas(datos):
    it = iter(os.fsdecode(datos).split("\0"))
    for estado in it:
        if estado:
            yield next(it)
            if estado.startswith(("R", "C")):
                yield next(it)


@dataclass(frozen=True)
class Cambios:
    base: str
    head: str
    rutas: frozenset
    locales: frozenset


def cambios(raiz, base="HEAD"):
    sha = revision(raiz, base)
    head = revision(raiz, "HEAD")

    def diff(*args):
        return set(_rutas(git(raiz, "diff", "--name-status", "-M", "-z", *args, "--")))

    nuevas = os.fsdecode(git(raiz, "ls-files", "--others", "--exclude-standard", "-z")).split("\0")
    # Los accesos directos locales de Windows no son insumos de la aplicación.
    locales = diff("--cached") | diff() | {r for r in nuevas if r and not r.lower().endswith(".lnk")}
    return Cambios(sha, head, frozenset(diff(sha, head) | locales), frozenset(locales))


def solo_casos(raiz, base, ruta):
    """Un cambio interno a test_* no modifica los ayudantes que otros archivos importan."""
    archivo = raiz / ruta
    if "/pruebas/" not in ruta or not archivo.name.startswith("test_") or not archivo.is_file():
        return False

    def contenido(datos):
        cuerpo = ast.parse(datos).body
        casos = {n.name for n in cuerpo if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and n.name.startswith("test_")}
        resto = [ast.dump(n) for n in cuerpo if getattr(n, "name", None) not in casos]
        return casos, resto

    anterior = subprocess.run(["git", "show", f"{base}:{ruta}"], cwd=raiz, capture_output=True)
    if anterior.returncode:
        return False
    try:
        antes, compartido = contenido(anterior.stdout)
        ahora, actual = contenido(archivo.read_bytes())
    except (SyntaxError, ValueError):
        return False
    return bool(antes) and antes <= ahora and compartido == actual


def ruta_explicita(raiz, texto):
    ruta = PurePosixPath(texto.replace("\\", "/"))
    if ruta.is_absolute() or ".." in ruta.parts or ":" in texto or not (raiz / ruta).is_file():
        raise ValueError(f"Se esperaba un archivo del repositorio relativo a la raíz: {texto}")
    return str(ruta)


def huella(raiz, estado, opciones):
    """Incluye cambios locales, entradas ignoradas del entorno y versión del selector sin guardar contenidos."""
    h = hashlib.sha256()
    h.update(repr((estado.base, estado.head, opciones)).encode())
    rutas = set(estado.locales) | {"sistema/.env", "sistema/pytest.ini", "herramientas/pruebas_afectadas.py"}
    rutas.update(a.relative_to(raiz).as_posix() for a in (raiz / "herramientas/impacto").glob("*.py"))
    for nombre in sorted(rutas):
        h.update(os.fsencode(nombre) + b"\0")
        archivo = raiz / nombre
        if archivo.is_symlink():
            h.update(os.fsencode(os.readlink(archivo)))
        elif archivo.is_file():
            with archivo.open("rb") as entrada:
                h.update(hashlib.file_digest(entrada, "sha256").digest())
        else:
            h.update(b"ausente")
    return h.hexdigest()
