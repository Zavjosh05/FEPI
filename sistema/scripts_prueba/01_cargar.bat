@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Cargar solicitudes (las del escenario y 2 adicionales por programa)" "cargar --extra 2" %1
