@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PS · 10a · Emitir Vale de Salida de Planta sin surtir (listo para vivero)" "avanzar --hasta vale_emitido" PS
