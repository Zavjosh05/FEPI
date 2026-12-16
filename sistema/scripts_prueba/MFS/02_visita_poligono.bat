@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "MFS · 02 · Visita tecnica de campo y levantamiento de poligono" "avanzar --hasta visita" MFS
