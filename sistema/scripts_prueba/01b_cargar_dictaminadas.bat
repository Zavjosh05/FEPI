@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Cargar el escenario de siempre (ya dictaminadas, una por perfil, y 2 adicionales por programa)" "cargar --extra 2" %1
