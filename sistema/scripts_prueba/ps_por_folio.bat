@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
if "%~1"=="" goto menu
wsl --exec bash scripts_prueba/ps_por_folio.sh %*
exit /b %ERRORLEVEL%

:menu
wsl --exec bash scripts_prueba/ps_por_folio.sh interactivo
set "resultado=%ERRORLEVEL%"
pause
exit /b %resultado%
