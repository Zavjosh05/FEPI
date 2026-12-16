@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 06 · Notificar resultados y cita de firma" "avanzar --hasta notificada" PEG
