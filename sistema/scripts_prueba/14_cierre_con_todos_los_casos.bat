@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "14 · Cierre completo con todos los casos (cerrados, devolución, reintegro, espera y padrón)" "avanzar --hasta cierre_variado"
