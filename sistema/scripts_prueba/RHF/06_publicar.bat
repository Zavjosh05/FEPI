@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 06 · Publicar resultados aprobados" "avanzar --hasta publicada" RHF
