@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
title Guardar un punto de regreso
set "NOMBRE="
set /p "NOMBRE=Nombre del punto (sin espacios; Enter = fecha y hora): "
wsl -e bash scripts_prueba/punto.sh guardar %NOMBRE%
echo.
pause
