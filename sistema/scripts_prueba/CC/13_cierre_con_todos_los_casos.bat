@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "CC · 13 · Cierre completo (FO-PB-509-A, devolución, reintegro, espera y padrón)" "avanzar --hasta cierre_variado" CC
