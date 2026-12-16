#!/usr/bin/env bash
# Corre una acción del escenario de prueba sobre la base del sistema levantado (docker compose up), un proceso por
# programa y todos a la vez; al final muestra lo de cada programa junto y el estado.
#   bash scripts_prueba/correr.sh "avanzar --hasta comite" CC PS
#   bash scripts_prueba/correr.sh "avanzar --hasta pagada"          (todos los programas cargados)
#   bash scripts_prueba/correr.sh cargar CC                         (la carga va en un solo proceso)
set -uo pipefail
cd "$(dirname "$0")/.."
orden=$1
shift
programas=$(echo "$*" | tr ',;a-z' '  A-Z')
manage() { gestionar_demo escenario_prueba "$@"; }

source scripts_prueba/gestor.sh || exit 1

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
            programas=$(manage programas | tr -d '\r') || exit 1
        fi
        if [ -z "$programas" ]; then
            echo "No hay programas cargados. Primero: 01_cargar.bat"
            exit 1
        fi
        for p in $programas; do
            if [[ ! $p =~ ^[A-Z0-9_]+$ ]]; then
                echo "Clave de programa inválida." >&2
                exit 1
            fi
        done
        temporal=$(mktemp -d) || exit 1
        echo "Corriendo a la vez: $programas"
        procesos=()
        for p in $programas; do
            # shellcheck disable=SC2086
            manage $orden --programa "$p" >"$temporal/$p.txt" 2>&1 &
            procesos+=("$!")
        done
        estado=0
        for proceso in "${procesos[@]}"; do
            wait "$proceso" || estado=1
        done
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
manage estado ${programas:+--programa $programas} || estado=1
exit "$estado"
