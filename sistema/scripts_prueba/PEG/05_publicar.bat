@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 05 · Publicar resultados aprobados por CASPEG" "avanzar --hasta publicada" PEG
