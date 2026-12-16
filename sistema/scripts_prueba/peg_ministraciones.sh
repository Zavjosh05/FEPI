#!/usr/bin/env bash
# Avance de un único folio en la demostración. Los hitos colectivos siguen en PEG/.
set -eu
cd "$(dirname "$0")/.."
uso() {
    echo "Uso: $0 listar | estado FOLIO | cierre FOLIO | 1..4 FOLIO [reportes|solicitud|enviado|verificado]" >&2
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
folio=${2:-}
modo=${3:-verificado}
if [[ $accion == interactivo ]]; then
    peg listar
    read -r -p "Folio de PEG (obligatorio): " folio
    [[ -n $folio ]] || uso
    echo "Cada ministración cubre tres reportes. Las anteriores quedan verificadas."
    read -r -p "Destino (estado, 1, 2, 3, 4 o cierre): " accion
    if [[ $accion == [1-4] ]]; then
        echo "reportes: validados por CASPEG | solicitud: aceptada por Finanzas"
        echo "enviado: pendiente en el portal | verificado: recepción verificada"
        read -r -p "Punto de parada: " modo
    fi
    if [[ $accion != estado ]]; then
        read -r -p "¿Avanzar $folio hasta $accion ($modo)? [s/N] " confirmar
        [[ $confirmar == [sS] ]] || exit 0
    fi
fi
case "$accion" in
    listar) [[ $# -le 1 ]] || uso; peg listar ;;
    estado) [[ -n $folio && $# -le 2 ]] || uso; peg estado --folio "$folio" ;;
    1|2|3|4|cierre)
        [[ -n $folio && -n $modo && $# -le 3 ]] || uso
        peg mover --hasta "$accion" --folio "$folio" --modo "$modo"
        ;;
    *) uso ;;
esac
