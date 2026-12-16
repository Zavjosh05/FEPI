@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 12 · Aviso de termino y verificacion en campo (antes de M2 y cierre)" "avanzar --hasta verificada" RHF
