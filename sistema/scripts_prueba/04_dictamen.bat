@echo off
setlocal
chcp 65001 >nul
call "%~dp0_correr.bat" "Dictamen tecnico y juridico" "avanzar --hasta dictaminada" %1
