#!/usr/bin/env bash
# Corre una acción del escenario de prueba sobre la base del sistema levantado (docker compose up), un proceso por
# programa y todos a la vez; al final muestra lo de cada programa junto y el estado.
#   bash scripts_prueba/correr.sh "avanzar --hasta comite" CC PS
#   bash scripts_prueba/correr.sh "avanzar --hasta pagada"          (todos los programas cargados)
#   bash scripts_prueba/correr.sh cargar CC                         (la carga va en un solo proceso)
set -u
cd "$(dirname "$0")/.."
orden=$1
shift
programas=$(echo "$*" | tr ',;a-z' '  A-Z')
manage() { docker compose exec -T web python manage.py escenario_prueba "$@"; }

if ! docker compose ps --status running --services 2>/dev/null | grep -qx web; then
    echo "El sistema no está levantado. En la carpeta sistema: docker compose up --build"
    exit 1
fi

case $orden in
    estado*|programas*)
        # shellcheck disable=SC2086
        manage $orden ${programas:+--programa $programas}
        exit $?
        ;;
    cargar*|plazos*|preparar*)
        # La carga registra acuses con un mismo contador de folios: en paralelo los programas solo se esperarían.
        # shellcheck disable=SC2086
        manage $orden ${programas:+--programa $programas}
        estado=$?
        ;;
    *)
        if [ -z "$programas" ]; then
            programas=$(manage programas | tr -d '\r')
        fi
        if [ -z "$programas" ]; then
            echo "No hay programas cargados. Primero: 01_cargar.bat"
            exit 1
        fi
        temporal=$(mktemp -d)
        echo "Corriendo a la vez: $programas"
        for p in $programas; do
            # shellcheck disable=SC2086
            manage $orden --programa "$p" >"$temporal/$p.txt" 2>&1 &
        done
        wait
        estado=0
        for p in $programas; do
            echo
            echo "===== $p ====="
            cat "$temporal/$p.txt"
            grep -q "CommandError\|Traceback" "$temporal/$p.txt" && estado=1
        done
        rm -rf "$temporal"
        ;;
esac

echo
echo "===== Dónde va cada solicitud ====="
# shellcheck disable=SC2086
manage estado ${programas:+--programa $programas}
exit $estado
