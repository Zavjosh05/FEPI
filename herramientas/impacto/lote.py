"""Puente con pytest. Se envía por entrada estándar al contenedor o al entorno de la Calculadora."""
import hashlib
import json
import sys
from importlib import metadata

import pytest


class Registro:
    def __init__(self):
        self.casos = []
        self.aprobadas = []
        self.omitidas = []

    def pytest_collection_finish(self, session):
        # Aquí conftest ya puso las marcas dinámicas, incluso en archivos que mezclan tandas.
        self.casos = [(item.nodeid, item.get_closest_marker("navegador") is not None) for item in session.items]

    def pytest_runtest_logreport(self, report):
        if report.skipped:
            self.omitidas.append(report.nodeid)
        if report.when == "call" and report.passed:
            self.aprobadas.append(report.nodeid)


def firma(casos):
    return hashlib.sha256(json.dumps(sorted(casos)).encode()).hexdigest()


def main():
    esperado, *args = sys.argv[1:]
    registro = Registro()
    rc = pytest.main(args, plugins=[registro])
    if rc:
        return rc
    if esperado == "inventario":
        versiones = {dist.name: dist.version for dist in metadata.distributions() if dist.name}
        entorno = firma([sys.version] + [f"{k}={v}" for k, v in versiones.items()])
        print("FEPI_CASOS=" + json.dumps([registro.casos, entorno]))
    elif registro.omitidas or firma(registro.aprobadas) != esperado:
        print("Tanda incompleta. Hay casos omitidos o la ejecución difiere de la selección.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
