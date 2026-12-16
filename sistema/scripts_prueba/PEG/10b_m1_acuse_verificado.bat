@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 10b · Confirmar y verificar acuse de deposito de M1" "avanzar --hasta pagada" PEG
