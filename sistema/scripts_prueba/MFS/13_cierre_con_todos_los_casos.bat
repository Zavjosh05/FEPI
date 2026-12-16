@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 13 · Cierre completo (ETF/FSC, devolución, reintegro, espera y padrón)" "avanzar --hasta cierre_variado" MFS
