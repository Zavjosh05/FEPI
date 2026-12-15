@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Elaborar el contrato y enviarlo a la Delegacion" "avanzar --hasta contrato" %1
