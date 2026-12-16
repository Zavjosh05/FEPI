@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PEG · 03 · Dictamen tecnico y dictamen juridico" "avanzar --hasta dictaminada" PEG
