@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
if "%~1"=="" goto menu
wsl --exec bash scripts_prueba/peg_ministraciones.sh %*
exit /b %ERRORLEVEL%

:menu
wsl --exec bash scripts_prueba/peg_ministraciones.sh interactivo
set "resultado=%ERRORLEVEL%"
pause
exit /b %resultado%
