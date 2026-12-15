@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
title Regresar a un punto guardado
wsl -e bash scripts_prueba/punto.sh lista
echo.
set "NOMBRE="
set /p "NOMBRE=Punto al que regresa: "
if "%NOMBRE%"=="" (echo Cancelado. & pause & exit /b)
echo.
echo Se pierde todo lo que se hizo despues de guardar ese punto, en la base y en los archivos subidos.
set "OK="
set /p "OK=Escriba SI para confirmar: "
if /i not "%OK%"=="SI" (echo Cancelado. & pause & exit /b)
wsl -e bash scripts_prueba/punto.sh regresar "%NOMBRE%"
echo.
pause
