@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PSA · 10a · Remitir M1 a la Fiduciaria (listo para emitir cheque en pantalla)" "avanzar --hasta m1_remitida" PSA
