@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 14 · Cierre completo (cerrados, devolución con planta, reintegro, espera y padrón)" "avanzar --hasta cierre_variado" RHF
