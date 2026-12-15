#!/bin/sh
# Arranque del contenedor web: si PREPARAR_SITIO=1 aplica migraciones, recolecta estáticos,
# carga catálogos y reglas y (si CARGAR_DEMO=1) los datos de demostración. Todo es idempotente.
set -e

if [ "${PREPARAR_SITIO:-0}" = "1" ]; then
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput --verbosity 0
    python manage.py cargar_catalogos
    python manage.py cargar_reglas
    if [ "${CARGAR_DEMO:-0}" = "1" ]; then
        # DEMO_ESCENARIO=corto: pocas solicitudes, una por perfil, listas para probar el Comité (W-63).
        if [ "${DEMO_ESCENARIO:-completo}" = "corto" ]; then
            python manage.py escenario_prueba cargar || echo "El escenario corto no se cargó; el sitio arranca sin cambios."
        else
            python manage.py cargar_demo
        fi
        python manage.py escenario_prueba plazos || echo "Los plazos de prueba no se actualizaron; el sitio arranca sin cambios."
    fi
fi

exec "$@"
