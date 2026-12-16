@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 15 · Cierre completo (12 reportes, devolución, reintegro, espera y padrón)" "avanzar --hasta cierre_variado" PEG
