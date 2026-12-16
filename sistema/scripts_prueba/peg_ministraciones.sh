#!/usr/bin/env bash
# Avance de PEG por folio en la demostración: uno, varios o todos los folios al mismo destino. Los hitos colectivos siguen
# en PEG/.
#   bash scripts_prueba/peg_ministraciones.sh 2 PEG-2026-AME-0001 enviado
#   bash scripts_prueba/peg_ministraciones.sh 3 PEG-2026-AME-0001 PEG-2026-TOL-0002 reportes
#   bash scripts_prueba/peg_ministraciones.sh cierre todos
set -eu
cd "$(dirname "$0")/.."
MODOS="reportes solicitud enviado verificado"
uso() {
    echo "Uso: $0 listar | estado FOLIO... | 1..4 FOLIO... [reportes|solicitud|enviado|verificado] | cierre FOLIO..." >&2
    echo "En lugar de los folios se puede escribir «todos»." >&2
    exit 2
}
if ! docker compose ps --status running --services 2>/dev/null | grep -qx web; then
    echo "Levante la demostración en sistema con docker compose up --build." >&2
    exit 1
fi
peg() {
    docker compose exec -T web python manage.py peg_ministraciones "$@"
}
accion=${1:-listar}
[[ $# -gt 0 ]] && shift
folios=("$@")
modo=verificado
if [[ $accion == interactivo ]]; then
    peg listar
    read -r -p "Folios de PEG (uno o varios separados con espacio, o «todos»): " entrada
    read -r -a folios <<<"$entrada"
    [[ ${#folios[@]} -gt 0 ]] || uso
    echo "Cada ministración cubre tres reportes. Las anteriores quedan verificadas."
    read -r -p "Destino (estado, 1, 2, 3, 4 o cierre): " accion
    if [[ $accion == [1-4] ]]; then
        echo "reportes: validados por CASPEG | solicitud: aceptada por Finanzas"
        echo "enviado: pendiente en el portal | verificado: recepción verificada"
        read -r -p "Punto de parada: " modo
    fi
    if [[ $accion != estado ]]; then
        read -r -p "¿Avanzar ${folios[*]} hasta $accion ($modo)? [s/N] " confirmar
        [[ $confirmar == [sS] ]] || exit 0
    fi
elif [[ ${#folios[@]} -gt 1 && " $MODOS " == *" ${folios[-1]} "* ]]; then
    modo=${folios[-1]}
    unset 'folios[-1]'
fi
case "$accion" in
    listar) [[ ${#folios[@]} -eq 0 ]] || uso; peg listar ;;
    estado) [[ ${#folios[@]} -gt 0 ]] || uso; peg estado --folio "${folios[@]}" ;;
    1|2|3|4|cierre)
        [[ ${#folios[@]} -gt 0 && " $MODOS " == *" $modo "* ]] || uso
        peg mover --hasta "$accion" --modo "$modo" --folio "${folios[@]}"
        ;;
    *) uso ;;
esac
