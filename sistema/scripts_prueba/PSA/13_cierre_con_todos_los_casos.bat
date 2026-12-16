@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PSA · 13 · Cierre completo (cheques, devolución, reintegro, espera y padrón)" "avanzar --hasta cierre_variado" PSA
