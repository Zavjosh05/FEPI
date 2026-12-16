@echo off
setlocal
chcp 65001 >nul
call "%~dp0..\_correr.bat" "PS · 09 · Firma de contrato y alta en portal" "avanzar --hasta firmada" PS
