"""Las fechas con hora que el código arma como texto (paneles de la bandeja, opciones de formularios, nombres de registros)
se muestran en la hora del centro de México, igual que las plantillas: la base guarda en UTC y un formato directo de un
valor UTC mostraría, por ejemplo, las 05:48 del día siguiente en lugar de las 23:48."""
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
# {valor:formato} con hora, o con fecha de un campo con hora (…_en, fecha_hora): cerca de medianoche cambia el día.
FORMATO_CON_HORA = re.compile(r"\{([^{}:]+):[^{}]*%H[^{}]*\}")
FECHA_DE_CAMPO_CON_HORA = re.compile(r"\{([^{}:]*(?:_en|fecha_hora)\)?):[^{}]*%[dY][^{}]*\}")


def test_las_horas_armadas_en_el_codigo_pasan_por_la_hora_local():
    malas = []
    for archivo in APP.rglob("*.py"):
        partes = archivo.relative_to(APP).parts
        if partes[0] in ("pruebas", ".venv") or "migrations" in partes:
            continue
        for n, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), 1):
            for valor in FORMATO_CON_HORA.findall(linea) + FECHA_DE_CAMPO_CON_HORA.findall(linea):
                if "localtime" not in valor and "ahora" not in valor:
                    malas.append(f"{archivo.relative_to(APP)}:{n}: {linea.strip()}")
    assert not malas, "Fechas con hora sin timezone.localtime():\n" + "\n".join(malas)
