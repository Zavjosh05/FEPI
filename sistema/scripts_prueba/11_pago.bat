@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Primer pago" "avanzar --hasta pagada" %1
