@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 07 · Elaborar contrato y enviar a Delegacion" "avanzar --hasta contrato" PEG
