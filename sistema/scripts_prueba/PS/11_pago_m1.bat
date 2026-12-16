@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PS · 11 · Solicitar y pagar primera ministracion (M1)" "avanzar --hasta pagada" PS
