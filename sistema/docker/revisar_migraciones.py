"""Revisión de las migraciones, aparte de las pruebas (que crean sus bases directo de los modelos, ``--no-migrations``):

1. ``makemigrations --check``: los modelos y las migraciones coinciden.
2. Una base nueva y vacía se migra desde cero con todas las migraciones, igual que la primera vez que arranca el sitio.

``docker/pruebas.sh`` la corre en paralelo con las pruebas rápidas. Usa la base ``<BD_NOMBRE>_migraciones`` y la borra al
terminar."""
import os
import subprocess
import sys

import psycopg

nombre = os.environ.get("BD_NOMBRE", "probosque") + "_migraciones"
conexion = dict(host=os.environ.get("BD_SERVIDOR", "bd"), port=os.environ.get("BD_PUERTO", "5432"),
                user=os.environ.get("BD_USUARIO", "probosque"), password=os.environ.get("BD_CONTRASENA", ""),
                dbname="postgres", autocommit=True)


def base(sql):
    with psycopg.connect(**conexion) as c:
        c.execute(sql)


def correr(*args, **entorno):
    r = subprocess.run([sys.executable, "manage.py", *args], env={**os.environ, **entorno}, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-3000:], sep="\n")
    return r.returncode


base(f'DROP DATABASE IF EXISTS "{nombre}"')
base(f'CREATE DATABASE "{nombre}"')
try:
    fallas = []
    if correr("makemigrations", "--check", "--dry-run"):
        fallas.append("hay cambios en los modelos sin migración")
    if correr("migrate", "--noinput", "-v", "0", BD_NOMBRE=nombre):
        fallas.append("una base nueva no se migra desde cero")
finally:
    base(f'DROP DATABASE IF EXISTS "{nombre}"')
print("Migraciones: " + ("; ".join(fallas) if fallas else "coinciden con los modelos y se aplican desde cero"))
sys.exit(1 if fallas else 0)
