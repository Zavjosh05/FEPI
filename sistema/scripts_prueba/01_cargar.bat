@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Cargar los cinco casos de cada programa, recien recibidos en la ventanilla" "cargar --inicio" %1
