@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 07 · Notificar resultados y cita de firma" "avanzar --hasta notificada" RHF
