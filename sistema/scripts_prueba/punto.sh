#!/usr/bin/env bash
# Puntos de regreso de la base de prueba: guarda la base y los archivos subidos, los lista o regresa a uno.
#   bash scripts_prueba/punto.sh guardar [nombre]
#   bash scripts_prueba/punto.sh lista
#   bash scripts_prueba/punto.sh regresar nombre
# Se guardan en ~/puntos_probosque de WSL, fuera del repositorio.
set -euo pipefail
cd "$(dirname "$0")/.."
DIR="$HOME/puntos_probosque"
mkdir -p "$DIR"
accion=${1:-lista}
nombre=$(echo "${2:-}" | tr -c 'A-Za-z0-9_\n-' '_')

if ! docker compose ps --status running --services 2>/dev/null | grep -qx web; then
    echo "El sistema no está levantado. En la carpeta sistema: docker compose up --build"
    exit 1
fi

case $accion in
    guardar)
        nombre=${nombre:-$(date +%d-%m_%H%M)}
        docker compose exec -T bd sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' >"$DIR/$nombre.dump"
        docker compose exec -T web tar -C /srv/archivos -czf - . >"$DIR/$nombre.archivos.tgz"
        echo "Punto «$nombre» guardado ($(du -h "$DIR/$nombre.dump" | cut -f1) de base)."
        ;;
    lista)
        echo "Puntos guardados (el más reciente primero):"
        ls -1t "$DIR" | sed -n 's/\.dump$//p' | sed 's/^/  /'
        ;;
    regresar)
        if [ -z "$nombre" ] || [ ! -f "$DIR/$nombre.dump" ]; then
            echo "No existe el punto «$nombre». Use: punto.sh lista"
            exit 1
        fi
        echo "Regresando a «$nombre»..."
        if [ -f "$DIR/$nombre.archivos.tgz" ]; then
            docker compose exec -T web sh -c 'find /srv/archivos -mindepth 1 -delete && tar -C /srv/archivos -xzf -' \
                <"$DIR/$nombre.archivos.tgz"
        fi
        docker compose exec -T bd sh -c 'dropdb -U "$POSTGRES_USER" --force "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
        docker compose exec -T bd sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' <"$DIR/$nombre.dump"
        docker compose exec -T web python manage.py escenario_prueba plazos >/dev/null
        echo "Listo: la base y los archivos quedaron como en «$nombre». Recargue la página."
        ;;
    *)
        echo "Uso: punto.sh guardar [nombre] | lista | regresar nombre"
        exit 1
        ;;
esac
