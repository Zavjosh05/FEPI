#!/usr/bin/env bash
# Avance de un único folio de PS en la demostración. Los avances de todos los casos siguen en PS/.
#   bash scripts_prueba/ps_por_folio.sh listar
#   bash scripts_prueba/ps_por_folio.sh estado PS-2026-AME-0001
#   bash scripts_prueba/ps_por_folio.sh vale PS-2026-AME-0001
set -eu
cd "$(dirname "$0")/.."
ETAPAS="visita validada dictaminada notificada contrato firmada vale planta m1 aviso verificada m2 cierre"
uso() {
    echo "Uso: $0 listar | estado FOLIO | ETAPA FOLIO" >&2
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
folio=${2:-}
if [[ $accion == interactivo ]]; then
    ps_folio listar
    read -r -p "Folio de PS (obligatorio): " folio
    [[ -n $folio ]] || uso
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
        read -r -p "¿Avanzar $folio hasta $accion? [s/N] " confirmar
        [[ $confirmar == [sS] ]] || exit 0
    fi
fi
case " listar estado $ETAPAS " in
    *" $accion "*) ;;
    *) uso ;;
esac
case "$accion" in
    listar) [[ $# -le 1 ]] || uso; ps_folio listar ;;
    estado) [[ -n $folio ]] || uso; ps_folio estado --folio "$folio" ;;
    *) [[ -n $folio ]] || uso; ps_folio mover --hasta "$accion" --folio "$folio" ;;
esac
