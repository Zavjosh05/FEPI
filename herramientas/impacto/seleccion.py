"""Índice de archivos de prueba y consumidores locales. No se importa el código analizado."""
import ast
from collections import defaultdict, deque
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import PurePosixPath
import re

from . import mapa


PRODUCTOS = ("sistema", "calculadora")
DOCUMENTOS = (".md", ".pdf", ".docx", ".png", ".jpg", ".jpeg")
HISTORIA = re.compile(r"(?:^|_)hu_(\d+)_(\d+)(?:_|$)")


def producto(ruta):
    return ruta.split("/", 1)[0]


def _importaciones(arbol, partes):
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                yield alias.name
        if isinstance(nodo, ast.ImportFrom):
            paquete = list(partes[:-nodo.level]) if nodo.level else []
            if nodo.module:
                paquete.append(nodo.module)
            base = ".".join(paquete)
            yield base
            for alias in nodo.names:
                yield f"{base}.{alias.name}"


@dataclass
class Indice:
    pruebas: dict = field(default_factory=lambda: {p: {} for p in PRODUCTOS})
    lectores: dict = field(default_factory=lambda: defaultdict(set))
    errores: set = field(default_factory=set)

    @classmethod
    def leer(cls, raiz):
        indice = cls()
        for p in PRODUCTOS:
            modulos = {}
            referencias = defaultdict(set)
            for archivo in sorted((raiz / p).rglob("*.py")):
                ruta = archivo.relative_to(raiz).as_posix()
                partes = archivo.relative_to(raiz / p).with_suffix("").parts
                if partes[0] in {"archivos_locales", "estaticos_recolectados", "resultados", ".venv", "datos"}:
                    continue
                nombre = ".".join(partes).removesuffix(".__init__")
                modulos[nombre] = ruta
                if p == "calculadora":
                    modulos[archivo.stem] = ruta
                try:
                    arbol = ast.parse(archivo.read_bytes(), filename=ruta)
                except (SyntaxError, ValueError):
                    indice.errores.add(p)
                    continue
                referencias[ruta].update(_importaciones(arbol, partes))
                if partes[0] == "pruebas" and archivo.name.startswith("test_"):
                    etiquetas = {archivo.stem}
                    etiquetas.update(n.name for n in ast.walk(arbol)
                                     if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))
                    indice.pruebas[p][ruta] = {f"{a}.{b}" for t in etiquetas for a, b in HISTORIA.findall(t)}
            for lector, nombres in referencias.items():
                for nombre in nombres:
                    if nombre in modulos:
                        indice.lectores[modulos[nombre]].add(lector)
        return indice

    def consumidores(self, origen):
        vistos = {origen}
        cola = deque([(origen, [origen])])
        while cola:
            actual, camino = cola.popleft()
            for lector in sorted(self.lectores.get(actual, ())):
                if lector in vistos:
                    continue
                vistos.add(lector)
                nuevo = camino + [lector]
                if lector in self.pruebas[producto(origen)]:
                    yield lector, " → ".join(nuevo)
                # Seguir las dependencias entre pruebas y ayudantes hasta agotar los consumidores.
                # Entre módulos de la aplicación se usa el mapa de operaciones. Seguir cada import de
                # recepcion.servicios arrastraría 127 archivos por cambiar solo la detección de duplicados.
                if "/pruebas/" in lector:
                    cola.append((lector, nuevo))


@dataclass
class Plan:
    indice: Indice
    archivos: dict = field(default_factory=dict)
    completas: dict = field(default_factory=dict)
    notas: list = field(default_factory=list)
    herramienta: bool = False

    def completa(self, p, motivo):
        self.completas.setdefault(p, motivo)
        for archivo in self.indice.pruebas[p]:
            self.archivos.setdefault(archivo, motivo)

    def ambas(self, motivo):
        for p in PRODUCTOS:
            self.completa(p, motivo)

    def agregar(self, p, patrones, causa):
        for patron in sorted(set(patrones.split())):
            encontrados = []
            for archivo, historias in self.indice.pruebas[p].items():
                nombre = PurePosixPath(archivo).stem.removeprefix("test_")
                if (any(fnmatchcase(h, patron) for h in historias) if patron[0].isdigit()
                        else fnmatchcase(nombre, patron)):
                    encontrados.append(archivo)
                    self.archivos.setdefault(archivo, f"{causa} → {patron}")
            if not encontrados:
                self.completa(p, f"{causa} → falta el grupo {patron}")

    def seleccionar(self, ruta, solo_casos=False, eliminado=False):
        archivo = PurePosixPath(ruta)
        p = producto(ruta)
        if ruta.startswith("herramientas/impacto/") or ruta == "herramientas/pruebas_afectadas.py":
            self.herramienta = True
            self.ambas("cambió el selector")
        elif eliminado and p in PRODUCTOS:
            self.completa(p, f"{ruta} → ruta eliminada o renombrada")
        elif ruta.startswith(("sistema/pruebas/", "calculadora/pruebas/")):
            if archivo.name in {"conftest.py", "__init__.py"}:
                self.completa(p, ruta)
                return
            alcanzados = {} if solo_casos else dict(self.indice.consumidores(ruta))
            if ruta in self.indice.pruebas[p]:
                alcanzados[ruta] = "prueba modificada"
            if not alcanzados:
                self.completa(p, f"{ruta} → prueba ausente o ayudante sin consumidores conocidos")
            self.archivos.update(alcanzados)
        elif ruta.startswith("datos_prueba_programas/"):
            clave = archivo.parts[1].split("_")[0].lower()
            if clave in {"cc", "ps", "rhf", "peg", "psa", "mfs"}:
                self.agregar("sistema", f"guia_{clave}* flujo_completo_{clave} 1.1 nucleo_documentos_prueba", ruta)
            elif clave == "crud":
                self.agregar("sistema", mapa.PUBLICAS, ruta)
            else:
                self.completa("sistema", ruta)
        elif ruta in ("herramientas/generar_datos_prueba_programas.py", "herramientas/casos_guia.py"):
            self.agregar("sistema", f"{mapa.GUIAS} {mapa.ADJUNTOS} nucleo_documentos_prueba", ruta)
        elif ruta.startswith(("calculadora/", "docs/")):
            grupos = [g for patron, g in mapa.CALCULADORA.items() if fnmatchcase(ruta, patron)]
            if grupos:
                self.agregar("calculadora", " ".join(grupos), ruta)
            else:
                self.completa("calculadora", ruta)
            if ruta.startswith(("calculadora/resultados/", "calculadora/src/prototipo_masa_forestal", "docs/")):
                self.agregar("sistema", mapa.SATELITE, ruta)
        elif p == "sistema":
            self.sistema(ruta, archivo)
        elif (ruta in {"AGENTS.md", "README.md", "sistema/README.md", "calculadora/README.md",
                       "calculadora/CHANGELOG.md", "sistema/docs/modelo_datos.md"} or
              (ruta.startswith("documentacion/") and archivo.suffix.lower() in DOCUMENTOS)):
            self.notas.append(f"{ruta} → documentación, revisar formato y enlaces")
        else:
            self.ambas(f"{ruta} → ruta sin clasificar")

    def sistema(self, ruta, archivo):
        relativa = ruta.removeprefix("sistema/")
        app = producto(relativa)
        if app == "reglas" or {"models", "migrations"} & set(archivo.parts) or archivo.stem == "models":
            self.completa("sistema", f"{ruta} → reglas, modelos o migraciones compartidos")
            return
        grupos = [g for patron, g in mapa.RUTAS.items() if fnmatchcase(relativa, patron)]
        if not grupos and app in mapa.APPS and archivo.suffix in {".html", ".py"}:
            grupos = [mapa.APPS[app]]
        if app == "datos" and archivo.stem in mapa.APPS:
            grupos.append(mapa.APPS[archivo.stem])
        if not grupos:
            self.completa("sistema", f"{ruta} → componente común o sin regla")
            return
        for prueba, camino in self.indice.consumidores(ruta):
            self.archivos.setdefault(prueba, camino)
        self.agregar("sistema", " ".join(grupos), ruta)


def seleccionar(indice, rutas, completa=False, solo_casos=(), eliminados=()):
    plan = Plan(indice)
    if completa:
        plan.ambas("se solicitó la validación completa")
        plan.herramienta = True
    for ruta in sorted(set(rutas)):
        plan.seleccionar(ruta, ruta in solo_casos, ruta in eliminados)
    for p in indice.errores:
        if any(producto(f) == p for f in plan.archivos):
            plan.completa(p, "hay módulos que no se pudieron analizar")
    return plan
