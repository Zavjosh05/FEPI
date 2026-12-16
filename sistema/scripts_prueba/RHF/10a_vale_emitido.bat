@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 10a · Emitir Vale de Salida de Planta (omite Mod. 1; listo para vivero)" "avanzar --hasta vale_emitido" RHF
