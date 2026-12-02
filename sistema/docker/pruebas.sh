#!/bin/sh
# Batería completa (comando por omisión del servicio «pruebas»):
#   0. en segundo plano, la revisión de las migraciones (las pruebas crean sus bases directo de los modelos):
#      modelos y migraciones coinciden y una base vacía se migra desde cero (docker/revisar_migraciones.py);
#   1. las rápidas (sin navegador) en paralelo con pytest-xdist; las pesadas arrancan primero (pruebas/conftest.py) y el
#      reparto de xdist da de dos en dos («--maxschedchunk 2»: por omisión manda bloques contiguos y todas las
#      pesadas caían en el mismo proceso), así que cada proceso empieza con una pesada y pide más al desocuparse;
#   2. los recorridos de navegador (Playwright), con menos procesos porque cada uno abre su Chromium.
# Variables: PRUEBAS_N (procesos de las rápidas, 10 por omisión), PRUEBAS_N_NAVEGADOR (procesos de los recorridos,
# 4 por omisión); con 0 corre en serie. PDF_REAL=1 y CAPTURAS=1 se heredan.
N="${PRUEBAS_N:-10}"
NN="${PRUEBAS_N_NAVEGADOR:-4}"
python docker/revisar_migraciones.py > /tmp/migraciones.log 2>&1 &
mig=$!
pytest -m "not navegador" -n "$N" --maxschedchunk 2 -q
r1=$?
pytest -m navegador -n "$NN" --maxschedchunk 2 -q
r2=$?
wait "$mig"
r0=$?
cat /tmp/migraciones.log
[ "$r0" -eq 0 ] && [ "$r1" -eq 0 ] && [ "$r2" -eq 0 ]
