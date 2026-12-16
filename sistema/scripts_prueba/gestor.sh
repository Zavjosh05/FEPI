#!/usr/bin/env bash
# Cargar desde sistema/. El gestor local es opcional y se instala fuera del repositorio.
# Con Docker disponible se exige el contenedor web para no operar sobre otra base por accidente.
if command -v docker >/dev/null; then
    if ! docker compose ps --status running --services 2>/dev/null | grep -qx web; then
        echo "Levante la demostración en sistema con docker compose up --build." >&2
        exit 1
    fi
    gestionar_demo() { docker compose exec -T web python manage.py "$@"; }
elif [[ -x "$HOME/.config/fepi/gestionar-demo" ]]; then
    gestionar_demo() { "$HOME/.config/fepi/gestionar-demo" "$@"; }
else
    echo "Falta Docker en WSL o el gestor de la demostración local. Consulte sistema/README.md." >&2
    exit 1
fi
