@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 06 · Publicar resultados aprobados" "avanzar --hasta publicada" MFS
