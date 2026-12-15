@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Visita de campo y poligono (PEG no lleva visita)" "avanzar --hasta visita" %1
