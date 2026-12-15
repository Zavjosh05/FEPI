@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Vale de Planta y salida del vivero (PS y RHF)" "avanzar --hasta planta" %1
