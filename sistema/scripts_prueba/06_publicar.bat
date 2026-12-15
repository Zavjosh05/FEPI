@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Publicar los resultados" "avanzar --hasta publicada" %1
