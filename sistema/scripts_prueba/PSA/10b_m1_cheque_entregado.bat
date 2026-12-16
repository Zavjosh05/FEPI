@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PSA · 10b · Emitir, enviar y entregar cheque de M1" "avanzar --hasta pagada" PSA
