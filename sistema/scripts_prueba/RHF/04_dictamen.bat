@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "RHF · 04 · Dictamen tecnico y dictamen juridico" "avanzar --hasta dictaminada" RHF
