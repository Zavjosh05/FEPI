@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0.."
set "TITULO=%~1"
set "ORDEN=%~2"
set "PROG=%~3"
title %TITULO%
echo.
echo   %TITULO%
echo.
if "%PROG%"=="" set /p "PROG=Programa (CC, MFS, PS, RHF, PSA, PEG; varios separados con espacio; Enter = todos): "
wsl -e bash scripts_prueba/correr.sh "%ORDEN%" %PROG%
set "RESULTADO=%ERRORLEVEL%"
echo.
pause
exit /b %RESULTADO%
