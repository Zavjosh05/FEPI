#!/usr/bin/env bash
# Avance de PS por folio en la demostración: uno, varios o todos los folios a la misma etapa.
#   bash scripts_prueba/ps_por_folio.sh listar
#   bash scripts_prueba/ps_por_folio.sh estado PS-2026-AME-0001
#   bash scripts_prueba/ps_por_folio.sh vale PS-2026-AME-0001
#   bash scripts_prueba/ps_por_folio.sh planta PS-2026-AME-0001 PS-2026-VAL-0003
#   bash scripts_prueba/ps_por_folio.sh m1 todos
set -eu
cd "$(dirname "$0")/.."
ETAPAS="visita validada dictaminada notificada contrato firmada vale planta m1 aviso verificada m2 cierre"
uso() {
    echo "Uso: $0 listar | estado FOLIO... | ETAPA FOLIO... (o «todos» en lugar de los folios)" >&2
    echo "Etapas: $ETAPAS" >&2
    exit 2
}
if ! docker compose ps --status running --services 2>/dev/null | grep -qx web; then
    echo "Levante la demostración en sistema con docker compose up --build." >&2
    exit 1
fi
ps_folio() {
    docker compose exec -T web python manage.py ps_por_folio "$@"
}
accion=${1:-listar}
[[ $# -gt 0 ]] && shift
folios=("$@")
if [[ $accion == interactivo ]]; then
    ps_folio listar
    read -r -p "Folios de PS (uno o varios separados con espacio, o «todos»): " entrada
    read -r -a folios <<<"$entrada"
    [[ ${#folios[@]} -gt 0 ]] || uso
    echo "Etapas (cada una hace también las anteriores que falten):"
    echo "  visita      visita de campo y polígono"
    echo "  validada    expediente validado por la Dirección"
    echo "  dictaminada dictámenes técnico y jurídico"
    echo "  (el Comité y la publicación son de todo el listado: PS/05_comite.bat y PS/06_publicar.bat)"
    echo "  notificada  resultado y cita de firma notificados"
    echo "  contrato    contrato en la Delegación"
    echo "  firmada     contrato firmado"
    echo "  vale        Vale de Planta emitido sin surtir"
    echo "  planta      vale surtido y salida del vivero"
    echo "  m1          primera ministración pagada"
    echo "  aviso       aviso de término entregado"
    echo "  verificada  verificación en campo"
    echo "  m2          ministraciones restantes pagadas, sin cerrar"
    echo "  cierre      expediente cerrado"
    echo "  estado      solo ver cómo va"
    read -r -p "Etapa: " accion
    if [[ $accion != estado ]]; then
        read -r -p "¿Avanzar ${folios[*]} hasta $accion? [s/N] " confirmar
        [[ $confirmar == [sS] ]] || exit 0
    fi
fi
case " listar estado $ETAPAS " in
    *" $accion "*) ;;
    *) uso ;;
esac
case "$accion" in
    listar) [[ ${#folios[@]} -eq 0 ]] || uso; ps_folio listar ;;
    estado) [[ ${#folios[@]} -gt 0 ]] || uso; ps_folio estado --folio "${folios[@]}" ;;
    *) [[ ${#folios[@]} -gt 0 ]] || uso; ps_folio mover --hasta "$accion" --folio "${folios[@]}" ;;
esac
