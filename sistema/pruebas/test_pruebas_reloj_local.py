"""U17 · Las pruebas escriben fechas con el día local del sistema, no con el del contenedor.

El servidor valida contra ``timezone.localdate()`` (America/Mexico_City). El contenedor de pruebas corre en UTC, así que
``date.today()`` o ``datetime.now()`` dan «mañana» de las 18:00 a la medianoche de México y una fecha de pago, de cheque o
de la guía queda «posterior a hoy». Con ``reloj.en`` se comprueba el cruce y con una revisión del código que ninguna
prueba vuelva a usar el reloj del contenedor."""
import re
from datetime import timezone as tz
from pathlib import Path

from django.utils import timezone

from nucleo import reloj

PRUEBAS = Path(__file__).resolve().parent
RELOJ_DEL_CONTENEDOR = re.compile(r"\b(?:date\.today|datetime\.(?:now|today|utcnow))\(\s*\)")


def test_u17_de_noche_el_dia_utc_ya_es_otro_y_el_local_no():
    with reloj.en("2026-12-12 19:30"):
        assert timezone.localdate().isoformat() == "2026-12-12"
        assert timezone.now().astimezone(tz.utc).date().isoformat() == "2026-12-13"
    with reloj.en("2026-12-13 00:30"):
        assert timezone.localdate().isoformat() == "2026-12-13"
        assert timezone.now().astimezone(tz.utc).date().isoformat() == "2026-12-13"


def test_u17_ninguna_prueba_usa_el_reloj_del_contenedor():
    usos = []
    for ruta in sorted(PRUEBAS.rglob("*.py")):
        if ruta.name == Path(__file__).name:
            continue
        for n, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            codigo = linea.split("#", 1)[0]
            if RELOJ_DEL_CONTENEDOR.search(codigo):
                usos.append(f"{ruta.relative_to(PRUEBAS)}:{n}: {linea.strip()}")
    assert not usos, "Usar timezone.localdate() o timezone.now():\n" + "\n".join(usos)
