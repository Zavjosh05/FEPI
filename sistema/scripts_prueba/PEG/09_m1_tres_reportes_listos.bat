@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 09 · Tres reportes de M1 validados por CASPEG (listo para pagar M1 a mano)" "avanzar --hasta m1_reportes" PEG
