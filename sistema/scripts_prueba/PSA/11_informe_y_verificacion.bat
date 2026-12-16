@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PSA · 11 · Informe final con comprobacion de gastos y verificacion en campo" "avanzar --hasta verificada" PSA
