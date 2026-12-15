@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Notificar los resultados" "avanzar --hasta notificada" %1
