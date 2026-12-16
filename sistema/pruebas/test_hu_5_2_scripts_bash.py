"""El lanzador debe conservar los errores incluso cuando el gestor no imprime nada."""
import os
from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.parametrize(("argumentos", "exito"), [
    (["simulacro", "PEG"], True),
    (["simulacro", "PEG", "PS"], False),
    (["simulacro", "CC"], False),
    (["simulacro"], False),
])
def test_hu_5_2_correr_conserva_errores(argumentos, exito):
    bash = shutil.which("bash" if os.name != "nt" else "wsl")
    if not bash:
        pytest.skip("Requiere Bash o WSL")
    # Se exporta una función que sustituye a Docker en Bash, sin tocar la base de demostración.
    simulacion = """
        docker() {
            if [[ $2 == ps ]]; then echo web; return 0; fi
            case "$*" in
                *" programas") echo "PEG PS"; return 4;;
                *" simulacro --programa PS") return 7;;
                *" estado --programa CC") return 8;;
                *) return 0;;
            esac
        }
        export -f docker
        bash scripts_prueba/correr.sh "$@"
    """
    comando = [bash, "-e", "bash"] if os.name == "nt" else [bash]
    resultado = subprocess.run(
        [*comando, "-s", "--", *argumentos], cwd=Path(__file__).resolve().parents[1],
        input=simulacion.encode(), capture_output=True, timeout=30,
    )
    assert resultado.returncode == (0 if exito else 1), resultado.stderr
