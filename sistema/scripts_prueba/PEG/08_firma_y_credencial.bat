@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 08 · Firma de contrato, alta en portal y credencial de Guardabosque" "avanzar --hasta firmada" PEG
