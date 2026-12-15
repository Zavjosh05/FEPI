@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Firma del contrato" "avanzar --hasta firmada" %1
